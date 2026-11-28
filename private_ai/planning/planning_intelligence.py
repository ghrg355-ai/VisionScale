"""Deterministic dependency planning; no task execution."""
import re
from private_ai.reasoning.reasoning_intelligence import infer
def build_plan(data):
    if not isinstance(data,dict): raise ValueError("Invalid plan")
    goal,tasks=data.get("goal"),data.get("tasks")
    if not isinstance(goal,str) or not 1<=len(goal.strip())<=500 or not isinstance(tasks,list) or not 1<=len(tasks)<=50: raise ValueError("Invalid goal or tasks")
    items={}
    for t in tasks:
        if not isinstance(t,dict): raise ValueError("Invalid task")
        i,title,deps,p=t.get("id"),t.get("title"),t.get("depends_on",[]),t.get("priority",3)
        if not isinstance(i,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}",i) or i in items or not isinstance(title,str) or not 1<=len(title.strip())<=200 or not isinstance(deps,list) or len(deps)>50 or any(not isinstance(d,str) for d in deps) or type(p) is not int or not 1<=p<=5: raise ValueError("Invalid or duplicate task")
        items[i]={"id":i,"title":title.strip(),"depends_on":sorted(set(deps)),"priority":p}
    for i,t in items.items():
        if i in t["depends_on"] or any(d not in items for d in t["depends_on"]): raise ValueError("Invalid dependency for "+i)
    done=set(); stages=[]
    while len(done)<len(items):
        ready=sorted((i for i,t in items.items() if i not in done and set(t["depends_on"])<=done),key=lambda i:(-items[i]["priority"],i))
        if not ready: raise ValueError("Circular dependency detected")
        stages.append(ready); done.update(ready)
    reasoning=data.get("reasoning")
    result=infer(reasoning) if reasoning is not None else None
    return {"goal":goal.strip(),"tasks":list(items.values()),"parallel_stages":stages,"sequential_order":[i for stage in stages for i in stage],"reasoning":result,"status":"draft","execution_enabled":False}

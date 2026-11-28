"""Bounded DAG workflow execution over the fixed internal tool allowlist."""
import json,re
from concurrent.futures import ThreadPoolExecutor
from private_ai.tools.tool_execution import TOOLS

def validate(d):
    if not isinstance(d,dict): raise ValueError("Object required")
    name=d.get("name"); steps=d.get("steps"); mode=d.get("mode","sequential")
    if not isinstance(name,str) or not 1<=len(name.strip())<=120 or mode not in ("sequential","parallel") or not isinstance(steps,list) or not 1<=len(steps)<=8: raise ValueError("Invalid workflow")
    nodes={}
    for s in steps:
        if not isinstance(s,dict): raise ValueError("Invalid step")
        i=s.get("id"); tool=s.get("tool"); deps=s.get("depends_on",[]); inp=s.get("input",{}); condition=s.get("condition")
        if not isinstance(i,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}",i) or i in nodes or not isinstance(tool,str) or tool not in TOOLS or not isinstance(inp,dict) or not isinstance(deps,list) or any(not isinstance(x,str) for x in deps) or len(set(deps))!=len(deps): raise ValueError("Invalid step fields")
        if condition is not None and (not isinstance(condition,dict) or not isinstance(condition.get("step"),str) or condition["step"] not in deps or condition.get("status") not in ("ok","error","skipped")): raise ValueError("Invalid condition")
        nodes[i]=dict(id=i,tool=tool,input=inp,depends_on=deps,condition=condition)
    for s in nodes.values():
        if any(x not in nodes for x in s["depends_on"]): raise ValueError("Unknown dependency")
        for v in s["input"].values():
            if isinstance(v,dict) and "$result" in v and (set(v)!={"$result"} or not isinstance(v["$result"],str) or v["$result"] not in s["depends_on"]): raise ValueError("Invalid result reference")
    remaining=set(nodes); done=set(); waves=[]
    while remaining:
        wave=[i for i in nodes if i in remaining and set(nodes[i]["depends_on"])<=done]
        if not wave: raise ValueError("Dependency cycle")
        waves.append(wave); done.update(wave); remaining.difference_update(wave)
    return dict(name=name.strip(),mode=mode,steps=list(nodes.values()),waves=waves)

def run(spec,call):
    nodes={s["id"]:s for s in spec["steps"]}; results={}
    def one(i):
        s=nodes[i]; c=s["condition"]
        if c and results[c["step"]]["status"]!=c["status"]: return dict(status="skipped",reason="Condition not met")
        if any(results[x]["status"]!="ok" for x in s["depends_on"] if not c or x!=c["step"]): return dict(status="skipped",reason="Dependency unsuccessful")
        try:
            inp={}
            for k,v in s["input"].items():
                if isinstance(v,dict) and "$result" in v:
                    prior=results[v["$result"]]
                    if prior["status"]!="ok": raise ValueError("Result unavailable")
                    inp[k]=prior["result"]
                else: inp[k]=v
            return dict(status="ok",result=call(s["tool"],inp))
        except Exception:
            return dict(status="error",reason="Tool rejected or failed")
    for wave in spec["waves"]:
        if spec["mode"]=="parallel":
            with ThreadPoolExecutor(max_workers=4) as pool: batch=list(pool.map(one,wave))
        else: batch=[one(i) for i in wave]
        results.update(zip(wave,batch))
    return dict(steps=results,status="error" if any(v["status"]=="error" for v in results.values()) else "completed",external_execution=False)

"""Automation registry and dry-run evaluator; never executes external actions."""
def validate(d):
    if not isinstance(d,dict): raise ValueError("Invalid automation")
    name=d.get("name"); level=d.get("level"); trigger=d.get("trigger","manual"); conditions=d.get("conditions",[])
    if not isinstance(name,str) or not 1<=len(name.strip())<=120 or type(level) is not int or not 0<=level<=15 or trigger not in ("manual","scheduled","event"): raise ValueError("Invalid name, level or trigger")
    if not isinstance(conditions,list) or len(conditions)>20: raise ValueError("Invalid conditions")
    for c in conditions:
        if not isinstance(c,dict) or not isinstance(c.get("key"),str) or not 1<=len(c["key"])<=64 or c.get("op") not in ("eq","ne") or type(c.get("value")) not in (str,int,bool): raise ValueError("Invalid condition")
    refs={}
    for k in ("plan_id","decision_id"):
        v=d.get(k)
        if v is not None and (type(v) is not int or not 1<=v<=2**63-1): raise ValueError("Invalid reference")
        refs[k]=v
    return dict(name=name.strip(),level=level,trigger=trigger,conditions=conditions,**refs)
def preview(spec,context):
    if not isinstance(context,dict) or len(context)>100: raise ValueError("Invalid context")
    checks=[]
    for c in spec["conditions"]:
        present=c["key"] in context
        v=context.get(c["key"])
        equal=type(v) is type(c["value"]) and v==c["value"]
        checks.append(dict(key=c["key"],passed=present and (equal if c["op"]=="eq" else not equal)))
    return dict(conditions=checks,conditions_met=all(c["passed"] for c in checks),execution_enabled=False,mode="dry_run")

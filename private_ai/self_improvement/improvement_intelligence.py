"""Bounded benchmark comparison and reversible evaluation profile selection."""
from private_ai.learning.learning_intelligence import clean
from mathematical_intelligence import calculate
from reasoning_intelligence import infer
import json
ORIGINS={"learning":"learning_proposals","correction":"corrections","math":"calculations","reasoning":"reasoning_history","planning":"plans","decision":"decisions","automation":"automation_events","agents":"agent_runs","workflow":"workflow_events","tool":"tool_runs","communication":"communications"}
def assess(con,d,enabled):
    if not isinstance(d,dict): raise ValueError("Object required")
    objective=clean(d.get("objective"),500)
    metrics=d.get("metrics")
    if not isinstance(metrics,list) or not 1<=len(metrics)<=20: raise ValueError("Invalid metrics")
    rows=[]; names=set()
    for m in metrics:
        if not isinstance(m,dict): raise ValueError("Invalid metric")
        name=clean(m.get("name"),100); direction=m.get("direction")
        if name in names or direction not in ("higher","lower"): raise ValueError("Invalid metric")
        names.add(name)
        before,after,tolerance=m.get("baseline"),m.get("candidate"),m.get("tolerance",0)
        if any(type(v) is not int or not 0<=v<=10**9 for v in (before,after,tolerance)): raise ValueError("Invalid measurement")
        delta=(after-before)*(1 if direction=="higher" else -1)
        rows.append(dict(name=name,unit=clean(m.get("unit"),40),direction=direction,baseline=before,candidate=after,tolerance=tolerance,delta=delta,regression=delta < -tolerance))
    refs=d.get("references",[])
    if not isinstance(refs,list) or len(refs)>20: raise ValueError("Invalid references")
    for ref in refs:
        if not isinstance(ref,dict) or not isinstance(ref.get("origin"),str) or ref["origin"] not in ORIGINS or type(ref.get("id")) is not int or not 1<=ref["id"]<=2**63-1: raise ValueError("Invalid reference")
        if not con.execute("SELECT 1 FROM "+ORIGINS[ref["origin"]]+" WHERE id=?",(ref["id"],)).fetchone(): raise ValueError("Missing reference")
    checks={}
    if "math_check" in d:
        if "Mathematics" not in enabled or not isinstance(d["math_check"],dict): raise ValueError("Math unavailable")
        m=d["math_check"]; checks["math_equal"]=calculate(m.get("left"),"simplify")==calculate(m.get("right"),"simplify")
    if "reasoning" in d:
        if not {"Reasoning","Mathematics"}<=enabled: raise ValueError("Reasoning unavailable")
        checks["contradictions"]=infer(d["reasoning"])["contradictions"]
    return dict(objective=objective,benchmark=clean(d.get("benchmark"),200),weakness=clean(d.get("weakness"),1000),proposal=clean(d.get("proposal"),2000),feedback=clean(d.get("feedback"),1000),metrics=rows,references=refs,checks=checks,eligible=any(x["delta"]>0 for x in rows) and not any(x["regression"] for x in rows) and checks.get("math_equal") is not False and not checks.get("contradictions"),measurement_origin="administrator_supplied")
def observed(con):
    out={}
    for table in ("communications","tool_runs"):
        rows=con.execute("SELECT status,duration_ms FROM "+table+" ORDER BY id DESC LIMIT 100").fetchall()
        out[table]={"sample_count":len(rows),"ok_count":sum(s=="ok" for s,_ in rows),"mean_duration_ms":round(sum(v for _,v in rows)/len(rows),2) if rows else None}
    return out

"""Deterministic advisory multi-criteria decisions; no execution."""
from fractions import Fraction
from private_ai.mathematics.mathematical_intelligence import calculate
from private_ai.reasoning.reasoning_intelligence import infer
from private_ai.planning.planning_intelligence import build_plan

def integer(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi: raise ValueError("Integer outside allowed range")
    return v
def label(v):
    if not isinstance(v,str) or not 1<=len(v.strip())<=200: raise ValueError("Invalid label")
    return v.strip()
def evaluate(d):
    if not isinstance(d,dict): raise ValueError("Invalid decision")
    goal=label(d.get("goal"))
    criteria,options=d.get("criteria"),d.get("options")
    if not isinstance(criteria,list) or not 1<=len(criteria)<=10 or not isinstance(options,list) or not 2<=len(options)<=20: raise ValueError("Invalid criteria or options count")
    weights={}
    for c in criteria:
        if not isinstance(c,dict): raise ValueError("Invalid criterion")
        n=label(c.get("name"))
        if n in weights: raise ValueError("Duplicate criterion")
        weights[n]=integer(c.get("weight"),1,100)
    rows=[]; names=set()
    for o in options:
        if not isinstance(o,dict): raise ValueError("Invalid option")
        n=label(o.get("name"))
        if n in names: raise ValueError("Duplicate option")
        names.add(n)
        scores=o.get("scores")
        if not isinstance(scores,dict) or set(scores)!=set(weights): raise ValueError("Scores must match criteria")
        contributions={k:Fraction(weights[k]*integer(scores[k],0,10),sum(weights.values())) for k in weights}
        score=sum(contributions.values())
        cost=integer(o.get("cost"),0,10**12); benefit=integer(o.get("benefit"),0,10**12)
        likelihood=integer(o.get("likelihood"),1,5); impact=integer(o.get("impact"),1,5)
        rows.append((score,{"name":n,"score":str(score),"contributions":{k:str(v) for k,v in contributions.items()},"cost":cost,"benefit":benefit,"net_benefit":calculate(f"{benefit}-{cost}","simplify"),"benefit_cost_ratio":str(Fraction(benefit,cost)) if cost else None,"risk_score":likelihood*impact}))
    rows.sort(key=lambda x:(-x[0],x[1]["name"]))
    reasoning=infer(d["reasoning"]) if d.get("reasoning") is not None else None
    plan=build_plan(d["plan"]) if d.get("plan") is not None else None
    return {"goal":goal,"weights":weights,"ranking":[v for _,v in rows],"top_options":[v["name"] for s,v in rows if s==rows[0][0]],"reasoning":reasoning,"plan":plan,"status":"draft","execution_enabled":False,"limitations":"Scores are supplied judgments. Risk and net benefit are separate indicators, not automatic ranking penalties. Costs and benefits must use the same unit and period."}

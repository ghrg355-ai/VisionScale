"""Supervised correction records; only knowledge content can be changed."""
from mathematical_intelligence import calculate
from reasoning_intelligence import infer
from private_ai.learning.learning_intelligence import clean
TARGETS={"communication":("communications","response"),"math":("calculations","result"),"reasoning":("reasoning_history","result"),"knowledge":("knowledge","content"),"research":("research_evidence","excerpt"),"planning":("plans","result"),"decision":("decisions","result"),"automation":("automation_events","detail"),"agents":("agent_runs","result"),"tool":("tool_runs","detail"),"workflow":("workflow_events","detail"),"learning":("learning_proposals","spec")}
def assess(con,d,enabled):
    if not isinstance(d,dict): raise ValueError("Object required")
    target=d.get("target"); rid=d.get("record_id")
    if not isinstance(target,str) or target not in TARGETS or type(rid) is not int or not 1<=rid<=2**63-1: raise ValueError("Invalid target")
    table,col=TARGETS[target]
    row=con.execute(f"SELECT {col} FROM {table} WHERE id=?",(rid,)).fetchone()
    if not row: raise ValueError("Record unavailable")
    severity=d.get("severity")
    if severity not in ("low","medium","high","critical"): raise ValueError("Invalid severity")
    replacement=clean(d.get("replacement"),4000)
    if replacement==row[0]: raise ValueError("No change")
    checks={}
    if "math_check" in d:
        if "Mathematics" not in enabled or not isinstance(d["math_check"],dict): raise ValueError("Math unavailable")
        m=d["math_check"]; checks["math_equal"]=calculate(m.get("left"),"simplify")==calculate(m.get("right"),"simplify")
    if "reasoning" in d:
        if not {"Reasoning","Mathematics"}<=enabled: raise ValueError("Reasoning unavailable")
        checks["contradictions"]=infer(d["reasoning"])["contradictions"]
    return dict(target=target,record_id=rid,severity=severity,category=clean(d.get("category"),100),error=clean(d.get("error"),1000),root_cause=clean(d.get("root_cause"),1000),original=clean(row[0],65536) if target!="knowledge" else row[0],replacement=replacement,checks=checks)

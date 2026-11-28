"""Human-reviewed knowledge proposals; no model training or code modification."""
import hashlib
from reasoning_intelligence import infer
from mathematical_intelligence import calculate
ORIGINS={"knowledge":("knowledge","content","approved=1"),"memory":("long_memory","content","approved=1"),"research":("research_evidence","excerpt","approved=1"),"math":("calculations","result","1=1"),"reasoning":("reasoning_history","result","1=1"),"planning":("plans","result","1=1"),"workflow":("workflow_events","detail","event='run_completed'")}
DEPARTMENTS={"knowledge":"Knowledge","memory":"Memory","research":"Research","math":"Mathematics","reasoning":"Reasoning","planning":"Planning","workflow":"Workflow"}
def clean(v,limit):
    if not isinstance(v,str) or not 1<=len(v.strip())<=limit: raise ValueError("Invalid text")
    return v.strip()
def fingerprint(s):
    return hashlib.sha256(" ".join(s.casefold().split()).encode()).hexdigest()
def assess(con,d,enabled):
    if not isinstance(d,dict): raise ValueError("Object required")
    objective=clean(d.get("objective"),500); title=clean(d.get("title"),200); category=clean(d.get("category"),100)
    dataset=clean(d.get("dataset"),100); source=d.get("source_id")
    if type(source) is not int or not 1<=source<=2**63-1 or not con.execute("SELECT 1 FROM knowledge_sources WHERE id=?",(source,)).fetchone(): raise ValueError("Registered source required")
    origin=d.get("origin","manual"); oid=d.get("origin_id")
    if origin=="manual": content=clean(d.get("content"),4000)
    else:
        if not isinstance(origin,str) or origin not in ORIGINS or DEPARTMENTS[origin] not in enabled or type(oid) is not int or not 1<=oid<=2**63-1: raise ValueError("Invalid or disabled origin")
        table,col,where=ORIGINS[origin]
        row=con.execute(f"SELECT {col} FROM {table} WHERE id=? AND {where}",(oid,)).fetchone()
        if not row: raise ValueError("Origin unavailable")
        content=clean(row[0],4000)
    digest=fingerprint(content)
    duplicate=any(fingerprint(row[0])==digest for row in con.execute("SELECT content FROM knowledge WHERE approved=1"))
    duplicate=duplicate or bool(con.execute("SELECT 1 FROM learning_proposals WHERE digest=?",(digest,)).fetchone())
    checks={}
    if "math_check" in d:
        if "Mathematics" not in enabled or not isinstance(d["math_check"],dict): raise ValueError("Math check unavailable")
        m=d["math_check"]; checks["math_equal"]=calculate(m.get("left"),"simplify")==calculate(m.get("right"),"simplify")
    if "reasoning" in d:
        if not {"Reasoning","Mathematics"}<=enabled: raise ValueError("Reasoning dependencies disabled")
        checks["contradictions"]=infer(d["reasoning"])["contradictions"]
    return dict(objective=objective,title=title,category=category,dataset=dataset,source_id=source,origin=origin,origin_id=oid,content=content,digest=digest,duplicate=duplicate,checks=checks)

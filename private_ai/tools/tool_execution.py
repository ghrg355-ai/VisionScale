"""Fixed internal tool allowlist; no arbitrary code, shell or network execution."""
import json
from mathematical_intelligence import calculate
from reasoning_intelligence import infer
from planning_intelligence import build_plan
from decision_intelligence import evaluate
from knowledge_management import retrieve_knowledge
from research_intelligence import build_report
from automation.engines.automation_intelligence import preview
TOOLS={"math":"Mathematics","reasoning":"Reasoning","knowledge":"Knowledge","research":"Research","planning":"Planning","decision":"Decision Making","automation":"Automation","agent_result":"Agents"}
def ident(v):
    if type(v) is not int or not 1<=v<=2**63-1: raise ValueError("Invalid record ID")
    return v
def execute(con,name,d,enabled):
    if name not in TOOLS or TOOLS[name] not in enabled: raise PermissionError("Tool department disabled")
    if not isinstance(d,dict): raise ValueError("Object input required")
    # Conservative dependency checks for nested engine calls.
    required={"reasoning":{"Mathematics","Knowledge"},"planning":{"Reasoning","Mathematics"},"decision":{"Mathematics","Reasoning","Planning"}}.get(name,set())
    if not required<=enabled: raise PermissionError("Enable dependencies: "+", ".join(sorted(required-enabled)))
    if name=="math": result=calculate(d.get("expression"),d.get("operation"))
    elif name=="reasoning": result=infer(d)
    elif name=="planning": result=build_plan(d)
    elif name=="decision": result=evaluate(d)
    elif name=="knowledge":
        q=d.get("query")
        if not isinstance(q,str) or not 1<=len(q.strip())<=200: raise ValueError("Invalid query")
        result=retrieve_knowledge(con,q)
    elif name=="research":
        tid=ident(d.get("id"))
        row=con.execute("SELECT question FROM research_tasks WHERE id=?",(tid,)).fetchone()
        if not row: raise ValueError("Research task not found")
        rows=con.execute("SELECT e.id,s.title,s.url,e.excerpt,e.reliability,e.assessment FROM research_evidence e JOIN knowledge_sources s ON s.id=e.source_id WHERE e.task_id=? AND e.approved=1 ORDER BY e.reliability DESC,e.id LIMIT 50",(tid,)).fetchall()
        result=build_report(row[0],rows)
    elif name=="automation":
        row=con.execute("SELECT spec FROM automation_tasks WHERE id=? AND approved=1",(ident(d.get("id")),)).fetchone()
        if not row: raise ValueError("Approved automation required")
        result=preview(json.loads(row[0]),d.get("context"))
    else:
        row=con.execute("SELECT result FROM agent_runs WHERE id=? AND approved=1",(ident(d.get("id")),)).fetchone()
        if not row: raise ValueError("Approved agent run required")
        result=json.loads(row[0])
    encoded=json.dumps(result,allow_nan=False)
    if len(encoded.encode())>65536: raise ValueError("Output exceeds limit")
    return result

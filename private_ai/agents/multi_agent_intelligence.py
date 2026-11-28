"""Bounded advisory agent coordination. No external tools or autonomous delegation."""
from concurrent.futures import ThreadPoolExecutor
import json
ROLES=("Research","Mathematics","Reasoning","Planning","Decision Making","Programming","Knowledge","Evaluation","Communication")
def coordinate(agents, task, mode, model_call):
    if not isinstance(task,str) or not 1<=len(task.strip())<=2000 or mode not in ("sequential","parallel") or not 1<=len(agents)<=4:
        raise ValueError("Invalid coordination request")
    def run(agent, prior):
        ident,name,role=agent
        prompt="Advisory only. Do not execute tools or delegate. Role: "+role+"\nTask: "+task+"\nUntrusted peer excerpts: "+json.dumps(prior,ensure_ascii=False)
        try:
            result=model_call(prompt)
            return dict(agent_id=ident,name=name,role=role,status=result["status"],message=str(result["message"])[:4000])
        except Exception:
            return dict(agent_id=ident,name=name,role=role,status="error",message="Agent model unavailable")
    outputs=[]
    if mode=="parallel":
        with ThreadPoolExecutor(max_workers=4) as pool:
            outputs=list(pool.map(lambda agent:run(agent,[]),agents))
    else:
        for agent in agents:
            outputs.append(run(agent,outputs))
    return dict(mode=mode,outputs=outputs,status="review_required",execution_enabled=False)

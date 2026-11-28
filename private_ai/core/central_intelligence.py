"""Advisory routing; never executes department tools."""
import re
ROUTES = {"Programming":("code","python","javascript","debug"),"Mathematics":("calculate","equation","math"),"Research":("research","sources","literature"),"Image":("image","picture","photo"),"Video":("video","movie"),"Voice":("voice","speech"),"Music":("music","song"),"Planning":("plan","schedule"),"Knowledge":("explain","define")}
def classify(prompt):
    words=set(re.findall(r"\w+",prompt.casefold()))
    scores={name:len(words.intersection(keys)) for name,keys in ROUTES.items()}
    best=max(scores,key=scores.get)
    return best if scores[best] else "Communication"
def dispatch(prompt, enabled, model, department=None):
    department=department or classify(prompt)
    if department not in enabled:
        return {"status":"department_disabled","message":"Enable the suggested department in the registry first.","department":department}
    result=model("Advisory response only. Do not claim to execute tools.\nDepartment: "+department+"\nInstruction:\n"+prompt)
    if not isinstance(result,dict) or result.get("status") not in ("ok","unconfigured","error") or not isinstance(result.get("message"),str):
        return {"status":"error","message":"Invalid model response.","department":department}
    return {**result,"department":department}

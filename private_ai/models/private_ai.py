"""VisionScale Pro private AI foundation."""
import json, os, urllib.request
from urllib.parse import urlsplit
def model_url(path):
    base=os.environ.get("VISION_OLLAMA_URL","http://127.0.0.1:11434").rstrip("/")
    if base not in ("http://127.0.0.1:11434","http://ollama:11434"):
        raise ValueError("Unsupported local model endpoint")
    return base+path
LEVELS = ["Manual","Assisted","Rule-based","Task","Workflow","Context-aware","Intelligent","Adaptive","Predictive","Multi-agent","Research","Learning","Development","Self-correction","Self-improvement","Controlled autonomous"]

def generation_payload(prompt,model,stream):
    payload={"model":model,"prompt":prompt,"stream":stream}
    from .skill_output_schema import skill_output_schema
    skill_format=skill_output_schema(prompt)
    if skill_format is not None:
        payload["format"],budget=skill_format
        payload["options"]={"temperature":0,"num_predict":budget}
        return payload
    # Explicit diagnostic-proposal requests use schema-constrained model output.
    # The schema is not an authorization grant; approval remains server-side.
    if "If a read-only system diagnostic is needed" in prompt and "diagnostic proposal" in prompt.casefold():
        payload["format"]={"type":"object","properties":{"capability":{"type":"string","enum":["diagnostics"]},"instruction":{"type":"string"}},"required":["capability","instruction"],"additionalProperties":False}
        payload["options"]={"temperature":0,"num_predict":256}
    return payload

def respond(prompt, model=None, personality=None):
    model=model or os.environ.get("VISION_MODEL")
    if not model:
        return {"status":"unconfigured","message":"Configure VISION_MODEL and start local Ollama."}
    if personality is not None:
        from private_ai.personalities.registry import model_payload
        payload=json.dumps(model_payload(personality,prompt,model,False)).encode()
    else:
        payload=json.dumps(generation_payload(prompt,model,False)).encode()
    req=urllib.request.Request(model_url("/api/generate"),data=payload,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as response:
        return {"status":"ok","message":json.load(response)["response"]}

def installed_models():
    with urllib.request.urlopen(model_url("/api/tags"),timeout=5) as response:
        data=json.load(response)
    return sorted({item["name"] for item in data["models"] if isinstance(item.get("name"),str)})

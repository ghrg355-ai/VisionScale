"""Consume actual Ollama NDJSON chunks, preserving partial output."""
import json, os, time, urllib.request
from private_ai.models.private_ai import model_url, generation_payload

MAX_FRAMES = 8192
MAX_SECONDS = 180
MAX_OUTPUT = 262144

def stream_response(prompt,model,checkpoint,personality=None):
    model=os.environ.get("VISION_MODEL") if model is None else model
    if not model: return {"status":"unconfigured","message":"Configure local model."}
    text=""
    try:
        if personality is not None:
            from private_ai.personalities.registry import model_payload
            payload=model_payload(personality,prompt,model,True)
        else:
            payload=generation_payload(prompt,model,True)
        req=urllib.request.Request(model_url("/api/generate"),data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
        deadline=time.monotonic()+MAX_SECONDS
        with urllib.request.urlopen(req,timeout=60) as response:
            for _ in range(MAX_FRAMES):
                if time.monotonic()>=deadline: break
                line=response.readline(1048577)
                if time.monotonic()>=deadline or not line: break
                if len(line)>1048576: raise ValueError("Oversized chunk")
                item=json.loads(line)
                if not isinstance(item,dict) or item.get("error"): raise ValueError("Model error")
                if "done" in item and type(item["done"]) is not bool: raise ValueError("Invalid completion marker")
                chunk=item.get("response","")
                if not isinstance(chunk,str) or len(text)+len(chunk)>MAX_OUTPUT: raise ValueError("Invalid output")
                text+=chunk
                if not checkpoint(text): return {"status":"error","message":text}
                if item.get("done") is True:
                    if not text.strip(): raise ValueError("Empty model output")
                    return {"status":"ok","message":text}
    except Exception:
        pass
    return {"status":"error","message":text or "Model stream interrupted."}

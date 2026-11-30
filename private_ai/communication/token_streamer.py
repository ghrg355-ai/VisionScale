"""Consume actual Ollama NDJSON chunks, preserving partial output."""
import json, os, urllib.request
from private_ai.models.private_ai import model_url, generation_payload

def stream_response(prompt,model,checkpoint,personality=None):
    model=model or os.environ.get("VISION_MODEL")
    if not model: return {"status":"unconfigured","message":"Configure local model."}
    text=""
    if personality is not None:
        from private_ai.personalities.registry import model_payload
        payload=model_payload(personality,prompt,model,True)
    else:
        payload=generation_payload(prompt,model,True)
    req=urllib.request.Request(model_url("/api/generate"),data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as response:
            while True:
                line=response.readline(1048577)
                if not line: break
                if len(line)>1048576: raise ValueError("Oversized chunk")
                item=json.loads(line)
                if item.get("error"): raise ValueError("Model error")
                chunk=item.get("response","")
                if not isinstance(chunk,str) or len(text)+len(chunk)>262144: raise ValueError("Invalid output")
                text+=chunk
                if not checkpoint(text): return {"status":"error","message":text}
                if item.get("done") is True: return {"status":"ok","message":text}
    except Exception:
        pass
    return {"status":"error","message":text or "Model stream interrupted."}

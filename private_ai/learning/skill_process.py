"""Separate trusted interpreter process; no generated Python or shell commands."""
import json
from pathlib import Path
import subprocess
import sys
from .skill_capabilities import check_artifact_restrictions

def _unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate worker response key")
        result[key]=value
    return result

def execute_isolated(artifact,value,policy):
    artifact,policy=check_artifact_restrictions(artifact,policy)
    if not isinstance(value,str) or len(value)>policy["max_input"]:
        raise ValueError("Policy input limit exceeded")
    if sys.platform!="linux":
        raise ValueError("Resource-limited worker unavailable on this platform")
    worker=Path(__file__).resolve().with_name("skill_worker.py")
    payload=json.dumps({"operations":artifact["operations"],"value":value,
                        "max_output":policy["max_output"]},ensure_ascii=True).encode("ascii")
    try:
        result=subprocess.run([sys.executable,"-I","-B","-S",str(worker)],input=payload,
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              env={},cwd="/",close_fds=True,timeout=3,check=True)
    except (OSError,subprocess.SubprocessError) as exc:
        raise ValueError("Isolated worker failed or exceeded limits") from exc
    if len(result.stdout)>200000:
        raise ValueError("Worker response too large")
    try:
        data=json.loads(result.stdout,object_pairs_hook=_unique_object)
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise ValueError("Invalid worker response") from exc
    if data=={"error":"policy_output_limit"}:
        raise ValueError("Policy output limit exceeded")
    if not isinstance(data,dict) or set(data)!={"output"} or not isinstance(data["output"],str) or len(data["output"])>policy["max_output"]:
        raise ValueError("Invalid worker response")
    return data["output"]

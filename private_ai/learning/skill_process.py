"""Separate trusted interpreter process; no generated Python or shell commands."""
import json
import os
from pathlib import Path
import subprocess
import sys
from .skill_capabilities import check_artifact_restrictions

def execute_isolated(artifact,value,policy):
    artifact,policy=check_artifact_restrictions(artifact,policy)
    if not isinstance(value,str) or len(value)>policy["max_input"]:
        raise ValueError("Policy input limit exceeded")
    if sys.platform!="linux":
        raise ValueError("Resource-limited worker unavailable on this platform")
    worker=Path(__file__).resolve().with_name("skill_worker.py")
    payload=json.dumps({"operations":artifact["operations"],"value":value,
                        "max_output":policy["max_output"]},ensure_ascii=False).encode("utf-8")
    try:
        result=subprocess.run([sys.executable,"-I",str(worker)],input=payload,
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              env={},cwd="/",close_fds=True,timeout=3,check=True)
    except (OSError,subprocess.SubprocessError) as exc:
        raise ValueError("Isolated worker failed or exceeded limits") from exc
    if len(result.stdout)>200000:
        raise ValueError("Worker response too large")
    data=json.loads(result.stdout)
    if not isinstance(data,dict) or set(data)!={"output"} or not isinstance(data["output"],str) or len(data["output"])>policy["max_output"]:
        raise ValueError("Invalid worker response")
    return data["output"]

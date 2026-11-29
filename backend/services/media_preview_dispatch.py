"""Trusted host-side dispatcher; never expose Docker access to the web process."""
import json
import subprocess
from backend.services.media_container_cleanup import ensure_removed
import uuid
from pathlib import Path

def dispatch_preview(job, resolve_record, staging, output, *, image, timeout=90, raw=False):
    if not isinstance(job,dict) or set(job)!={"owner","source_id","kind"}:
        raise ValueError("Invalid job")
    owner,key,kind=job["owner"],job["source_id"],job["kind"]
    if not isinstance(owner,str) or not owner or len(owner)>256:
        raise ValueError("Invalid owner")
    if not isinstance(key,str) or uuid.UUID(key).hex!=key or kind not in ("thumbnail","clip"):
        raise ValueError("Invalid job")
    record=resolve_record(owner,key)
    if not record or record["owner"]!=owner or record["id"]!=key:
        raise LookupError("Source unavailable")
    staging,output=Path(staging).resolve(strict=True),Path(output).resolve(strict=True)
    if not staging.is_dir() or not output.is_dir() or staging==output or staging in output.parents or output in staging.parents:
        raise ValueError("Invalid dedicated directories")
    if any("," in str(p) for p in (staging,output)):
        raise ValueError("Invalid mount path")
    source=staging/key
    if source.is_symlink() or not source.is_file() or source.stat().st_size>64*1024*1024:
        raise ValueError("Invalid staged source")
    if not isinstance(timeout,int) or not 1<=timeout<=180:
        raise ValueError("Invalid deadline")
    envelope=json.dumps({"job":job,"record":{k:record[k] for k in ("id","owner","mime")}}).encode()
    name="vision-preview-"+uuid.uuid4().hex
    command=["docker","run","--rm","--name",name,"--pull","never","-i","--network","none","--user","10001:10001","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges:true","--memory","768m","--cpus","1","--pids-limit","64","--tmpfs","/tmp:rw,noexec,nosuid,nodev,size=96m","--mount",f"type=bind,src={staging},dst=/staging,readonly","--mount",f"type=bind,src={output},dst=/output",image]
    if raw:
        command[-1:]=["--entrypoint","python",image,"-m","workers.media_preview_raw"]
    try:
        result=subprocess.run(command,input=envelope,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout,check=True)
        if len(result.stdout)>8192:
            raise ValueError("Invalid worker response")
        response=json.loads(result.stdout)
        if not isinstance(response,dict) or set(response)!={"preview_id","content_type","metadata"}:
            raise ValueError("Invalid worker response")
        key=response["preview_id"]
        if not isinstance(key,str) or uuid.UUID(key).hex!=key:
            raise ValueError("Invalid preview ID")
        expected="image/jpeg" if kind=="thumbnail" else "video/mp4"
        if response["content_type"]!=expected or not isinstance(response["metadata"],dict):
            raise ValueError("Invalid preview output")
        return response
    finally:
        ensure_removed(name)

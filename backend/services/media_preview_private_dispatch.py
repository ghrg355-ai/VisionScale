"""Trusted Linux host service; run under the same UID as the worker (10001)."""
import os
from backend.services.media_preview_raw_output import read_raw_preview
from backend.services.media_preview_job_workspace import job_workspace
from backend.services.media_preview_dispatch import dispatch_preview
from backend.services.media_signature import screen_signature
from io import BytesIO
from backend.services.media_preview_capacity import preview_slot
from backend.services.media_preview_verify_dispatch import verify_preview

def private_dispatch(job,resolve_record,staging,workspace_parent,storage,*,image,timeout=90,capacity=2):
    if os.getuid()!=10001:
        raise RuntimeError("Dedicated worker host UID required")
    if not isinstance(job,dict) or set(job)!={"owner","source_id","kind"}:
        raise ValueError("Invalid job")
    owner,key=job["owner"],job["source_id"]
    storage.check_owner(owner)
    record=resolve_record(owner,key)
    if not record or record["owner"]!=owner or record["id"]!=key:
        raise LookupError("Source unavailable")
    with preview_slot(workspace_parent,capacity), job_workspace(workspace_parent,staging,key) as (inputs,outputs):
        result=dispatch_preview(job,lambda a,b:record,inputs,outputs,image=image,timeout=timeout,raw=True)
        data=read_raw_preview(outputs)
        screen_signature(BytesIO(data),result["content_type"])
        verify_preview(data,result["content_type"],image=image,workspace_parent=workspace_parent)
        return {"preview_id":storage.put(owner,result["content_type"],data),"content_type":result["content_type"],"metadata":result["metadata"]}

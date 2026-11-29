"""Worker-side adapter. Deployment must isolate filesystem, network and resources."""
from pathlib import Path
from uuid import UUID
from backend.services.media_preview_pipeline import create_preview

def run_preview_job(storage, staging_root, job, resolve_staged_record):
    if not isinstance(job,dict) or set(job)!={"owner","source_id","kind"}:
        raise ValueError("Invalid job")
    owner=job["owner"]
    storage.check_owner(owner)
    source_id=job["source_id"]
    if not isinstance(source_id,str) or UUID(source_id).hex!=source_id:
        raise ValueError("Invalid source ID")
    if job["kind"] not in ("thumbnail","clip"):
        raise ValueError("Invalid kind")
    record=resolve_staged_record(owner,source_id)
    if not record or record["owner"]!=owner or record["id"]!=source_id:
        raise LookupError("Source unavailable")
    root=Path(staging_root).resolve(strict=True)
    path=(root/source_id).resolve(strict=True)
    if path.parent!=root or path.name!=source_id:
        raise ValueError("Invalid staged path")
    return create_preview(storage,owner,path,record["mime"],kind=job["kind"])

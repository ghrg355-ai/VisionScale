"""Trusted Linux host service; run under the same UID as the worker (10001)."""
import os
import sqlite3
import stat
import tempfile
from backend.services.media_video_validation import validate_video
from contextlib import closing
from pathlib import Path
from backend.services.media_preview_job_workspace import job_workspace
from backend.services.media_preview_dispatch import dispatch_preview
from backend.services.media_preview_storage import MAX_ITEM
from backend.services.media_signature import screen_signature
from io import BytesIO
from backend.services.media_preview_capacity import preview_slot
from backend.services.media_image_validation import validate_image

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
        result=dispatch_preview(job,lambda a,b:record,inputs,outputs,image=image,timeout=timeout)
        path=outputs/"previews.db"
        info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size>MAX_ITEM+1024*1024:
            raise ValueError("Invalid output database")
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            rows=db.execute("SELECT id,owner,mime,length(data) FROM media_previews LIMIT 2").fetchall()
            if len(rows)!=1 or rows[0][:3]!=(result["preview_id"],owner,result["content_type"]) or not 0<rows[0][3]<=MAX_ITEM:
                raise ValueError("Invalid output record")
            data=db.execute("SELECT data FROM media_previews WHERE id=?",(result["preview_id"],)).fetchone()[0]
        screen_signature(BytesIO(data),result["content_type"])
        if result["content_type"]=="image/jpeg":
            meta=validate_image(BytesIO(data),"image/jpeg")
            if max(meta["width"],meta["height"])>480:
                raise ValueError("Oversized thumbnail")
        elif result["content_type"]=="video/mp4":
            with tempfile.TemporaryDirectory(dir=workspace_parent) as temp:
                video=Path(temp)/"preview.mp4"
                video.write_bytes(data)
                meta=validate_video(video,"video/mp4")
                if meta["width"]>640 or meta["height"]>360 or meta["duration"]>15.1 or meta["fps"]>24.1:
                    raise ValueError("Invalid preview limits")
        else:
            raise ValueError("Unsupported preview output")
        return {"preview_id":storage.put(owner,result["content_type"],data),"content_type":result["content_type"],"metadata":result["metadata"]}

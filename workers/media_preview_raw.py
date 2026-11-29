"""One-shot worker. Only a dedicated trusted staging directory is mounted."""
import json
import sys
from pathlib import Path
from backend.services.media_preview_storage import PreviewStorage
from backend.services.media_preview_worker import run_preview_job

def main():
    raw=sys.stdin.buffer.read(8193)
    if len(raw)>8192:
        raise ValueError("Job too large")
    envelope=json.loads(raw)
    if not isinstance(envelope,dict) or set(envelope)!={"job","record"}:
        raise ValueError("Invalid envelope")
    record=envelope["record"]
    if not isinstance(record,dict) or set(record)!={"id","owner","mime"}:
        raise ValueError("Invalid record")
    storage=PreviewStorage(Path("/tmp/previews.db"))
    result=run_preview_job(storage,Path("/staging"),envelope["job"],lambda owner,key:record)
    mime,data=storage.get(envelope["job"]["owner"],result["preview_id"])
    if mime!=result["content_type"]:
        raise ValueError("Invalid artifact type")
    with Path("/output/preview.bin").open("xb") as stream:
        stream.write(data)
    print(json.dumps(result,allow_nan=False))

if __name__=="__main__":
    main()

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
    storage=PreviewStorage(Path("/output/previews.db"))
    result=run_preview_job(storage,Path("/staging"),envelope["job"],lambda owner,key:record)
    print(json.dumps(result,allow_nan=False))

if __name__=="__main__":
    main()

"""Bounded subprocess inspection; still quarantined, not a malware verdict."""
import os,sys,json,subprocess,tempfile,threading
from pathlib import Path
slots=threading.BoundedSemaphore(2)
def inspect(name,data):
    if len(data)>5*1024**2 or not slots.acquire(blocking=False): raise ValueError("Unavailable")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                result=subprocess.run([sys.executable,"-I",str(Path(__file__).with_name("document_parser.py").resolve()),Path(name).suffix.lower()],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,cwd=tmp,env={"PATH":os.defpath,"LANG":"C.UTF-8"},check=True)
                if len(result.stdout)>150000: raise ValueError()
                return json.loads(result.stdout)
            except (subprocess.SubprocessError,OSError,ValueError) as exc: raise ValueError("Inspection rejected") from exc
    finally: slots.release()

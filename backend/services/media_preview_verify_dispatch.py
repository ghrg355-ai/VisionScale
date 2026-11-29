"""Trusted host launcher for independent preview decoding."""
import subprocess
import tempfile
import uuid
from pathlib import Path

def verify_preview(data,mime,*,image,workspace_parent,timeout=150):
    if type(timeout) is not int or not 1<=timeout<=150:
        raise ValueError("Invalid deadline")
    if mime not in ("image/jpeg","video/mp4") or not isinstance(data,bytes) or not 0<len(data)<=8*1024*1024:
        raise ValueError("Invalid preview")
    if not isinstance(image,str) or not image or image.startswith("-"):
        raise ValueError("Invalid trusted image")
    name="vision-verify-"+uuid.uuid4().hex
    with tempfile.TemporaryDirectory(dir=workspace_parent) as temp:
        root=Path(temp)
        path=root/"preview"
        path.write_bytes(data)
        path.chmod(0o444)
        root.chmod(0o755)
        if "," in str(root):
            raise ValueError("Invalid mount path")
        command=["docker","run","--rm","--name",name,"--pull","never",
                 "--network","none","--user","10001:10001","--read-only",
                 "--cap-drop","ALL","--security-opt","no-new-privileges:true",
                 "--memory","768m","--cpus","1","--pids-limit","64",
                 "--tmpfs","/tmp:rw,noexec,nosuid,nodev,size=96m",
                 "--mount",f"type=bind,src={root},dst=/verify,readonly",
                 "--entrypoint","python",image,"-m","workers.media_preview_verify",mime]
        try:
            subprocess.run(command,check=True,timeout=timeout,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        finally:
            subprocess.run(["docker","rm","-f",name],timeout=15,check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

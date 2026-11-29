"""Verify cleanup even when Docker auto-removes the container."""
import subprocess
def ensure_removed(name):
    subprocess.run(["docker","rm","-f",name],timeout=15,check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    result=subprocess.run(["docker","ps","-a","--filter","name=^/"+name+"$","--format","{{.Names}}"],timeout=15,check=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    if result.stdout.strip():
        raise RuntimeError("Container cleanup not confirmed")

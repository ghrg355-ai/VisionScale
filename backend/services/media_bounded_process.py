"""Linux subprocess runner with bounded stdout and a shared deadline."""
import os
import selectors
import subprocess
import time

def bounded_run(command, payload, timeout, limit=8192):
    deadline=time.monotonic()+timeout
    with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        try:
            with selectors.DefaultSelector() as sel:
                os.set_blocking(proc.stdin.fileno(),False)
                os.set_blocking(proc.stdout.fileno(),False)
                sel.register(proc.stdin,selectors.EVENT_WRITE)
                sel.register(proc.stdout,selectors.EVENT_READ)
                offset=0
                output=bytearray()
                while sel.get_map():
                    remaining=deadline-time.monotonic()
                    if remaining<=0:
                        raise subprocess.TimeoutExpired(command,timeout)
                    events=sel.select(remaining)
                    for key,_ in events:
                        if key.fileobj is proc.stdin:
                            try:
                                offset+=os.write(proc.stdin.fileno(),payload[offset:])
                            except BrokenPipeError:
                                offset=len(payload)
                            if offset==len(payload):
                                sel.unregister(proc.stdin)
                                proc.stdin.close()
                        else:
                            chunk=os.read(proc.stdout.fileno(),min(4096,limit+1-len(output)))
                            if not chunk:
                                sel.unregister(proc.stdout)
                            else:
                                output.extend(chunk)
                                if len(output)>limit:
                                    raise ValueError("Worker response exceeds limit")
                code=proc.wait(timeout=max(0,deadline-time.monotonic()))
                if code:
                    raise subprocess.CalledProcessError(code,command)
                return bytes(output)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()

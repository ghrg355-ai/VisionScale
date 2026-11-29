"""Linux host-local capacity gate. All dispatchers must share a trusted lock directory."""
import fcntl
import os
from pathlib import Path
from contextlib import contextmanager

class PreviewBusy(RuntimeError):
    pass

@contextmanager
def preview_slot(directory,capacity=2):
    if type(capacity) is not int or not 1<=capacity<=8:
        raise ValueError("Invalid capacity")
    root=Path(directory).resolve(strict=True)
    for index in range(capacity):
        fd=os.open(root/f"slot-{index}.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        try:
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                continue
            yield
            return
        finally:
            os.close(fd)
    raise PreviewBusy("Preview capacity exhausted")

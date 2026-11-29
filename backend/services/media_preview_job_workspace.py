"""Host-side workspace preparation; parent must be trusted and not web writable."""
import os
import stat
import tempfile
from pathlib import Path
from contextlib import contextmanager
from uuid import UUID

MAX_SOURCE=64*1024*1024

@contextmanager
def job_workspace(parent, staging, source_id):
    if not isinstance(source_id,str) or UUID(source_id).hex!=source_id:
        raise ValueError("Invalid source ID")
    parent=Path(parent).resolve(strict=True)
    staging=Path(staging).resolve(strict=True)
    if parent==staging or parent in staging.parents or staging in parent.parents:
        raise ValueError("Workspace must be separate")
    with tempfile.TemporaryDirectory(prefix="preview-",dir=parent) as temp:
        root=Path(temp)
        inputs=root/"input"
        outputs=root/"output"
        inputs.mkdir(mode=0o755)
        outputs.mkdir(mode=0o700)
        directory=os.open(staging,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            fd=os.open(source_id,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
            with os.fdopen(fd,"rb") as src:
                info=os.fstat(src.fileno())
                if not stat.S_ISREG(info.st_mode) or not 0<info.st_size<=MAX_SOURCE:
                    raise ValueError("Invalid source")
                total=0
                with (inputs/source_id).open("xb") as dst:
                    while True:
                        chunk=src.read(1024*1024)
                        if not chunk:
                            break
                        total+=len(chunk)
                        if total>MAX_SOURCE:
                            raise ValueError("Source exceeds limit")
                        dst.write(chunk)
                after=os.fstat(src.fileno())
                if total!=info.st_size or after.st_mtime_ns!=info.st_mtime_ns or after.st_ctime_ns!=info.st_ctime_ns:
                    raise ValueError("Source changed during snapshot")
        finally:
            os.close(directory)
        (inputs/source_id).chmod(0o444)
        inputs.chmod(0o555)
        try:
            yield inputs,outputs
        finally:
            inputs.chmod(0o755)

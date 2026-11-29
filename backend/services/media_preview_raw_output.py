"""Read a single worker artifact without parsing worker-controlled databases."""
import os
import stat
from backend.services.media_preview_storage import MAX_ITEM

def read_raw_preview(directory):
    fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        artifact=os.open("preview.bin",os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
        with os.fdopen(artifact,"rb") as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or not 0<before.st_size<=MAX_ITEM or before.st_nlink!=1:
                raise ValueError("Invalid preview artifact")
            data=stream.read(MAX_ITEM+1)
            after=os.fstat(stream.fileno())
            if len(data)!=before.st_size or len(data)>MAX_ITEM or (before.st_mtime_ns,before.st_ctime_ns)!=(after.st_mtime_ns,after.st_ctime_ns):
                raise ValueError("Preview artifact changed")
            return data
    finally:
        os.close(fd)

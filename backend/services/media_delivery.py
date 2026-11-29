"""Delivery primitives. Caller must authorize and open each media stream."""
from contextlib import contextmanager
from tempfile import SpooledTemporaryFile
from zipfile import ZipFile, ZIP_STORED
from pathlib import PurePath
import re
from backend.services.media_download_contract import delivery_mode

MAX_BYTES = 256 * 1024 * 1024
CHUNK = 64 * 1024

def safe_name(name):
    name = re.sub(r"[^A-Za-z0-9._-]", "_", str(name))[:120].strip(".")
    return name or "media"

@contextmanager
def prepare_delivery(items, max_bytes=MAX_BYTES):
    """Items are (id, filename, open binary stream); never accept client paths."""
    mode = delivery_mode([item[0] for item in items])
    if type(max_bytes) is not int or not 1 <= max_bytes <= MAX_BYTES:
        raise ValueError("Invalid size limit")
    total = 0
    def copy(source, target):
        nonlocal total
        while True:
            chunk = source.read(CHUNK)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValueError("Delivery exceeds size limit")
            target.write(chunk)
    with SpooledTemporaryFile(max_size=1024*1024, mode="w+b") as output:
        if mode == "individual_file":
            _, name, source = items[0]
            copy(source, output)
            filename = safe_name(name)
        else:
            filename = "media.zip"
            with ZipFile(output, "w", compression=ZIP_STORED) as archive:
                for index, (_, name, source) in enumerate(items, 1):
                    with archive.open(f"{index:02d}_{safe_name(name)}", "w") as entry:
                        copy(source, entry)
        output.seek(0)
        yield filename, output

"""Offline restore only; backups contain sensitive plaintext data."""
import os, sqlite3, sys
from pathlib import Path
from contextlib import closing
os.umask(0o077)
if len(sys.argv)!=4 or sys.argv[1] not in ("backup","restore"):
    raise SystemExit("Usage: backup.py backup|restore SOURCE DESTINATION")
mode,src,dst=sys.argv[1:]
src,dst=Path(src).resolve(),Path(dst).resolve()
if not src.is_file() or dst.exists(): raise SystemExit("Source must exist and destination must not exist")
if mode=="restore" and os.environ.get("VISION_OFFLINE_RESTORE")!="1":
    raise SystemExit("Stop application and set VISION_OFFLINE_RESTORE=1")
with closing(sqlite3.connect(src.as_uri()+"?mode=ro",uri=True)) as source:
    if source.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise SystemExit("Source integrity failed")
    fd=os.open(dst,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    with closing(sqlite3.connect(dst)) as target:
        source.backup(target)
        if target.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise SystemExit("Destination integrity failed")
print("Copy completed; protect destination as sensitive data")

"""Local operator-only recovery. Never publish database snapshots."""
import os, sqlite3
from pathlib import Path
from contextlib import closing

def verify(con):
    if con.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or con.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Database integrity failure")

def copy_database(source,destination,restore=False):
    src,dst=Path(source).resolve(),Path(destination).absolute()
    if not src.is_file(): raise ValueError("Missing source")
    if restore and os.environ.get("VISION_OFFLINE_RESTORE")!="1":
        raise ValueError("Offline restore confirmation required")
    with closing(sqlite3.connect(src.as_uri()+"?mode=ro",uri=True)) as con:
        verify(con)
        fd=os.open(dst,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        os.close(fd)
        try:
            with closing(sqlite3.connect(dst)) as target:
                con.backup(target)
                verify(target)
                if restore:
                    with target:
                        target.execute("DELETE FROM auth_sessions")
                        target.execute("UPDATE messaging_jobs SET status='uncertain' WHERE status='processing'")
        except BaseException:
            dst.unlink(missing_ok=True)
            raise

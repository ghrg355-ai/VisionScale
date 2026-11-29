"""Local operator-only recovery. Never publish database snapshots."""
import os, sqlite3, hashlib
from pathlib import Path
from contextlib import closing

def verify(con):
    if con.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or con.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Database integrity failure")
    if con.execute("SELECT 1 FROM sqlite_master WHERE type=\u0027table\u0027 AND name=\u0027attachments\u0027").fetchone():
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type=\u0027table\u0027 AND name=\u0027attachment_blobs\u0027").fetchone():
            if con.execute("SELECT 1 FROM attachments LIMIT 1").fetchone(): raise ValueError("Missing attachment storage")
        else:
            for size,digest,data in con.execute("SELECT a.size,a.sha256,b.content FROM attachments a LEFT JOIN attachment_blobs b ON b.id=a.id"):
                if data is None or len(data)!=size or hashlib.sha256(data).hexdigest()!=digest: raise ValueError("Attachment integrity failure")

    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='generated_documents'").fetchone():
        for size,digest,data in con.execute("SELECT size,digest,content FROM generated_documents"):
            if not isinstance(data,bytes) or len(data)!=size or hashlib.sha256(data).hexdigest()!=digest:
                raise ValueError("Generated document integrity failure")

    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='research_drafts'").fetchone():
        from private_ai.knowledge.reviewed_research import evidence_snapshot
        for draft_id,owner in con.execute("SELECT id,owner_id FROM research_drafts"):
            evidence_snapshot(con,owner,draft_id)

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

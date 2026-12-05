"""Local operator-only recovery. Never publish database snapshots."""
import os, sqlite3, hashlib
from pathlib import Path
from contextlib import closing

def _verify_skill_schema(con):
    """A recorded skill migration must not lose its required table."""
    tables={row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "schema_migrations" not in tables:
        return
    required={10:"research_skill_proposals",11:"research_skill_test_runs",
              12:"research_skill_reviews",13:"research_skill_installations",
              15:"research_skill_policies",16:"research_skill_policy_history",17:"master_skill_learning"}
    for (version,) in con.execute("SELECT version FROM schema_migrations"):
        if version == 18 and "skill_registry_versions" not in tables:
            raise ValueError("Missing migrated skill table: skill_registry_versions")
        if version in required and required[version] not in tables:
            raise ValueError("Missing migrated skill table: "+required[version])


def verify(con):
    _verify_skill_schema(con)
    if [tuple(r) for r in con.execute("PRAGMA integrity_check")]!=[("ok",)] or con.execute("PRAGMA foreign_key_check").fetchone():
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
            if not evidence_snapshot(con,owner,draft_id):
                raise ValueError("Research evidence unavailable")

    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='research_knowledge_versions'").fetchone():
        from private_ai.knowledge.reviewed_research import verify_knowledge_history
        verify_knowledge_history(con)

    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name IN ('research_skill_proposals','research_skill_test_runs','research_skill_reviews','research_skill_installations')").fetchone():
        from private_ai.learning.skill_recovery import verify_skill_history
        verify_skill_history(con)

def copy_database(source,destination,restore=False):
    src,dst=Path(source).resolve(),Path(destination).absolute()
    if not src.is_file(): raise ValueError("Missing source")
    if restore and os.environ.get("VISION_OFFLINE_RESTORE")!="1":
        raise ValueError("Offline restore confirmation required")
    with closing(sqlite3.connect(src.as_uri()+"?mode=ro",uri=True)) as con:
        con.execute("BEGIN")
        verify(con)
        fd=os.open(dst,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        os.close(fd)
        try:
            with closing(sqlite3.connect(dst)) as target:
                target.execute("PRAGMA foreign_keys=ON")
                con.backup(target)
                verify(target)
                if restore:
                    with target:
                        target.execute("DELETE FROM auth_sessions")
                        target.execute("UPDATE messaging_jobs SET status='uncertain' WHERE status='processing'")
                        tables={r[0] for r in target.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                        # Previews are temporary, session-scoped outputs, not restored records.
                        if "media_previews" in tables:
                            target.execute("DELETE FROM media_previews")
                        if "private_research_jobs" in tables:
                            target.execute("UPDATE private_research_jobs SET status='failed',updated_at=CURRENT_TIMESTAMP WHERE status IN ('queued','running')")
                        if "private_research_schedules" in tables:
                            target.execute("UPDATE private_research_schedules SET status='paused' WHERE status='active'")
                        if "ai_control" in tables:
                            target.execute("UPDATE ai_control SET paused=1 WHERE id=1")
                        if "ai_admin_identity" in tables:
                            target.execute("UPDATE ai_admin_identity SET enabled=0 WHERE id=1")
                        from security.approval_revocation import revoke_unexecuted
                        revoked=revoke_unexecuted(target)
                        if revoked and "ai_admin_audit" in tables:
                            import json
                            target.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('recovery','unused_approvals_revoked',?)",(json.dumps({"count":revoked}),))
                        if "ai_service_credentials" in tables:
                            target.execute("INSERT INTO ai_service_credentials(id,digest,expires) VALUES(1,?,0) ON CONFLICT(id) DO UPDATE SET digest=excluded.digest,expires=0",("0"*64,))
                        if "research_skill_installations" in tables:
                            target.execute("UPDATE research_skill_installations SET enabled=0")
                        if "research_skill_reviews" in tables:
                            target.execute("""INSERT INTO research_skill_reviews(owner_id,proposal_id,proposal_sha256,decision,review_note)
                                SELECT r.owner_id,r.proposal_id,r.proposal_sha256,'revoked','Offline restore: fresh review required'
                                FROM research_skill_reviews r WHERE r.decision='approved'
                                AND r.id=(SELECT max(x.id) FROM research_skill_reviews x WHERE x.owner_id=r.owner_id AND x.proposal_id=r.proposal_id)""")
                    verify(target)
        except BaseException:
            dst.unlink(missing_ok=True)
            raise

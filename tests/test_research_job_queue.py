import sqlite3
from pathlib import Path
import pytest
from private_ai.research.job_queue import enqueue,get_job,run_one

@pytest.fixture
def con():
    db=sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys=ON")
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    for name in ("006_research_drafts.sql","008_research_jobs.sql","009_research_schedules.sql"):
        db.executescript((root/name).read_text())
    db.executescript("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);"
                     "CREATE TABLE main_admin_identity(account_id INTEGER);"
                     "INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);"
                     "INSERT INTO main_admin_identity VALUES(1);")
    db.executescript("CREATE TABLE ai_control(id INTEGER PRIMARY KEY,paused INTEGER); INSERT INTO ai_control VALUES(1,0);")
    from security.research_manifest import schema
    db.executescript('CREATE TABLE ai_permission_revision(id INTEGER PRIMARY KEY,revision INTEGER); INSERT INTO ai_permission_revision VALUES(1,0);')
    with db:
        schema(db)
    yield db
    db.close()

INTENT={"command":"research","topic":"Image processing"}

def test_owner_scope(con):
    jid=enqueue(con,"1",INTENT)
    assert get_job(con,"1",jid)["status"]=="queued"
    assert get_job(con,"2",jid) is None
    with pytest.raises(PermissionError):
        enqueue(con,"2",INTENT)

def test_network_disabled(con):
    jid=enqueue(con,"1",INTENT)
    with pytest.raises(PermissionError):
        run_one(con,provider=None,fetcher=None)
    assert get_job(con,"1",jid)["status"]=="queued"

def test_revoked_admin(con):
    jid=enqueue(con,"1",INTENT)
    with con:
        con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
    assert run_one(con,provider=None,fetcher=None,allow_network=True)==jid
    assert get_job(con,"1",jid)["status"]=="failed"

def test_queue_bound(con):
    for _ in range(5):
        enqueue(con,"1",INTENT)
    with pytest.raises(ValueError):
        enqueue(con,"1",INTENT)


class Provider:
    def search(self,query,limit):
        from private_ai.research.search_provider import SearchResult
        return [SearchResult("Research","https://example.org/article","Evidence")]

def page(url):
    from private_ai.research.html_extract import PageEvidence
    return PageEvidence(url,"Research","A text filter can be evaluated against a known expected output.")

def test_worker_persists_unverified_evidence(con):
    from private_ai.knowledge.research_store import get_draft
    jid=enqueue(con,"1",INTENT)
    assert run_one(con,provider=Provider(),fetcher=page,allow_network=True)==jid
    job=get_job(con,"1",jid)
    assert job["status"]=="completed"
    draft=get_draft(con,"1",job["draft_id"])
    assert draft["status"]=="awaiting_review"
    assert draft["report"]["trusted"] is False
    assert len(draft["report"]["references"])==1
    assert get_draft(con,"2",job["draft_id"]) is None

def test_revocation_during_fetch(con):
    jid=enqueue(con,"1",INTENT)
    def revoke(url):
        with con:
            con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
        return page(url)
    run_one(con,provider=Provider(),fetcher=revoke,allow_network=True)
    assert get_job(con,"1",jid)["status"]=="failed"
    assert not con.execute("SELECT 1 FROM research_drafts").fetchone()

def test_no_evidence(con):
    jid=enqueue(con,"1",INTENT)
    def unavailable(url):
        raise OSError("Unavailable")
    run_one(con,provider=Provider(),fetcher=unavailable,allow_network=True)
    assert get_job(con,"1",jid)["status"]=="failed"
    assert not con.execute("SELECT 1 FROM research_drafts").fetchone()

def test_completion_failure_rolls_back_draft(con):
    jid=enqueue(con,"1",INTENT)
    con.execute("CREATE TRIGGER reject_completion BEFORE UPDATE ON private_research_jobs WHEN NEW.status='completed' BEGIN SELECT RAISE(ABORT,'test'); END")
    run_one(con,provider=Provider(),fetcher=page,allow_network=True)
    assert get_job(con,"1",jid)["status"]=="failed"
    assert not con.execute("SELECT 1 FROM research_drafts").fetchone()
    assert not con.execute("SELECT 1 FROM research_draft_sources").fetchone()


@pytest.mark.parametrize("sql", [
    "UPDATE private_research_jobs SET topic='Unapproved topic'",
    "UPDATE private_research_jobs SET command='skill-research'",
    "UPDATE ai_permission_revision SET revision=revision+1",
    "DELETE FROM research_task_manifests",
])
def test_manifest_rejects_stale_or_changed_task(con,sql):
    jid=enqueue(con,"1",INTENT)
    with con:
        con.execute(sql)
    class NoNetwork:
        def search(self,*args):
            pytest.fail("Invalid scope reached network")
    assert run_one(con,provider=NoNetwork(),fetcher=None,allow_network=True)==jid
    assert get_job(con,"1",jid)["status"]=="failed"


def test_manifest_rechecked_during_fetch(con):
    jid=enqueue(con,"1",INTENT)
    def change(url):
        with con:
            con.execute("UPDATE private_research_jobs SET topic='Changed'")
        return page(url)
    run_one(con,provider=Provider(),fetcher=change,allow_network=True)
    assert get_job(con,"1",jid)["status"]=="failed"
    assert not con.execute("SELECT 1 FROM research_drafts").fetchone()

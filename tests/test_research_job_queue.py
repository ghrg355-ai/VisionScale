import sqlite3
from pathlib import Path
import pytest
from private_ai.research.job_queue import enqueue,get_job,run_one

@pytest.fixture
def con():
    db=sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys=ON")
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    for name in ("006_research_drafts.sql","008_research_jobs.sql"):
        db.executescript((root/name).read_text())
    db.executescript("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);"
                     "CREATE TABLE main_admin_identity(account_id INTEGER);"
                     "INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);"
                     "INSERT INTO main_admin_identity VALUES(1);")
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

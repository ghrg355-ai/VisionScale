import sqlite3
from contextlib import closing
from pathlib import Path
import pytest
from private_ai.research.task_history import list_jobs
from private_ai.research.read_snapshot import read_snapshot

@pytest.fixture
def con():
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys=ON")
        root=Path(__file__).resolve().parents[1]/"database/migrations"
        for name in ("006_research_drafts.sql","008_research_jobs.sql","009_research_schedules.sql"):
            db.executescript((root/name).read_text())
        db.executescript("""
        CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);
        INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);
        CREATE TABLE main_admin_identity(account_id INTEGER);
        INSERT INTO main_admin_identity VALUES(1);
        INSERT INTO private_research_jobs(id,owner_id,command,topic,status,created_at) VALUES
            ('a','1','research','first','queued','2026-01-01'),
            ('b','1','research','second','failed','2026-01-01'),
            ('c','2','research','private','queued','2026-01-02');
        """)
        yield db

def test_history_filters_and_order(con):
    assert [r["id"] for r in list_jobs(con,"1")]==["b","a"]
    assert [r["id"] for r in list_jobs(con,"1",status="queued")]==["a"]
    assert [r["id"] for r in list_jobs(con,"1",limit=1)]==["b"]
    assert list_jobs(con,"1",status="completed")==[]
    assert not con.in_transaction

def test_history_rejects_invalid_filters_and_access(con):
    for limit in (0,101,True,"25"):
        with pytest.raises(ValueError):
            list_jobs(con,"1",limit=limit)
    with pytest.raises(ValueError):
        list_jobs(con,"1",status="unknown")
    with pytest.raises(PermissionError):
        list_jobs(con,"2")
    con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
    with pytest.raises(PermissionError):
        list_jobs(con,"1")
    assert con.in_transaction
    con.rollback()
    assert len(list_jobs(con,"1"))==2

def test_snapshot_preserves_outer_transaction(con):
    con.execute("UPDATE private_research_jobs SET status='running' WHERE id='a'")
    with read_snapshot(con):
        assert con.in_transaction
        assert list_jobs(con,"1",status="running")[0]["id"]=="a"
    assert con.in_transaction
    con.rollback()
    assert list_jobs(con,"1",status="running")==[]


def test_stop_is_owner_scoped_and_terminal(con):
    from private_ai.research.task_history import stop_job
    assert stop_job(con,"1","c") is None
    with pytest.raises(PermissionError):
        stop_job(con,"2","c")
    assert stop_job(con,"1","a")=="failed"
    with pytest.raises(ValueError):
        stop_job(con,"1","a")
    assert con.execute("SELECT status FROM private_research_jobs WHERE id='c'").fetchone()==("queued",)

def test_supervisor_requires_explicit_network(con):
    from private_ai.research.supervisor import cycle
    with pytest.raises(PermissionError):
        cycle(con,provider=None,fetcher=None)
    with pytest.raises(ValueError):
        cycle(con,provider=None,fetcher=None,allow_network=True,limit=6)

def test_supervisor_bounded_cycle(con,monkeypatch):
    from private_ai.research import supervisor
    calls=[]
    monkeypatch.setattr(supervisor,"expire_interrupted_jobs",lambda db:1)
    monkeypatch.setattr(supervisor,"tick",lambda db,limit:["scheduled"])
    def run(db,**kwargs):
        assert kwargs["allow_network"] is True
        calls.append(1)
        return str(len(calls))
    monkeypatch.setattr(supervisor,"run_one",run)
    assert supervisor.cycle(con,provider=None,fetcher=None,allow_network=True,limit=2)=={"expired":1,"scheduled":["scheduled"],"processed":["1","2"]}
    assert len(calls)==2

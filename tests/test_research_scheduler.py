import sqlite3
from pathlib import Path
import pytest
from private_ai.research.scheduler import create_schedule,list_schedules,change_status,tick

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
    yield db
    db.close()

def create(con,mode="continuous",interval=None):
    return create_schedule(con,"1","research","Image restoration",mode,interval,now=1000)

@pytest.mark.parametrize("mode,interval",[("daily",86400),("weekly",604800),("monthly",2592000),("continuous",900)])
def test_cadences(con,mode,interval):
    create(con,mode)
    assert tick(con,now=1000+interval-1)==[]
    assert len(tick(con,now=1000+interval))==1
    assert tick(con,now=1000+interval)==[]
    assert list_schedules(con,"1")[0]["next_run"]==1000+2*interval

def test_pause_resume_cancel(con):
    sid=create(con)
    assert len(tick(con,now=1900))==1
    assert change_status(con,"1",sid,"pause",now=1900)
    assert con.execute("SELECT status FROM private_research_jobs").fetchone()[0]=="failed"
    assert tick(con,now=3000)==[]
    assert change_status(con,"1",sid,"resume",now=3000)
    assert len(tick(con,now=3900))==1
    assert change_status(con,"1",sid,"cancel")
    with pytest.raises(ValueError):
        change_status(con,"1",sid,"resume")
    assert tick(con,now=9999)==[]

def test_scope_and_revocation(con):
    sid=create(con)
    assert not list_schedules(con,"2")
    with pytest.raises(PermissionError):
        change_status(con,"2",sid,"pause")
    with con:
        con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
    assert tick(con,now=1900)==[]
    assert list_schedules(con,"1")[0]["status"]=="paused"

def test_no_backfill_or_overlap(con):
    create(con)
    assert len(tick(con,now=10000))==1
    assert tick(con,now=20000)==[]
    with con:
        con.execute("UPDATE private_research_jobs SET status='completed'")
    assert len(tick(con,now=20000))==1

def test_global_queue_capacity(con):
    for _ in range(6):
        create(con)
    assert len(tick(con,now=1900))==5
    assert tick(con,now=1900)==[]

@pytest.mark.parametrize("interval",[0,899,31536001,True,None])
def test_invalid_custom_interval(con,interval):
    with pytest.raises(ValueError):
        create(con,"custom",interval)

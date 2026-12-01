"""SQLite concurrency regression tests; network and draft persistence are mocked."""
import sqlite3
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from pathlib import Path
import pytest
from private_ai.research import job_queue as worker
from private_ai.research import scheduler

@pytest.fixture
def database(tmp_path):
    path=tmp_path/'research.sqlite'
    with closing(connect(path)) as con:
        con.executescript("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER); INSERT INTO auth_accounts VALUES(1,'admin',0); CREATE TABLE main_admin_identity(account_id INTEGER); INSERT INTO main_admin_identity VALUES(1); CREATE TABLE research_drafts(id TEXT PRIMARY KEY); CREATE TABLE ai_control(id INTEGER PRIMARY KEY,paused INTEGER); INSERT INTO ai_control VALUES(1,0);")
        root=Path(__file__).resolve().parents[1]/'database/migrations'
        for name in ('008_research_jobs.sql','009_research_schedules.sql'):
            con.executescript((root/name).read_text())
        from security.research_manifest import schema
        con.executescript('CREATE TABLE ai_permission_revision(id INTEGER PRIMARY KEY,revision INTEGER); INSERT INTO ai_permission_revision VALUES(1,0);')
        with con:
            schema(con)
    return path

def connect(path):
    con=sqlite3.connect(path,timeout=5)
    con.execute('PRAGMA foreign_keys=ON')
    return con

def old(con,jid):
    with con:
        con.execute("UPDATE private_research_jobs SET status='running',updated_at=datetime('now','-2 hours') WHERE id=?",(jid,))

def enqueue(con):
    return worker.enqueue(con,'1',{'command':'research','topic':'test'})

def test_submission_releases_full_queue(database):
    with closing(connect(database)) as con:
        ids=[enqueue(con) for _ in range(5)]
        old(con,ids[0])
        new=enqueue(con)
        assert worker.get_job(con,'1',ids[0])['status']=='failed'
        assert worker.get_job(con,'1',new)['status']=='queued'
        assert con.execute("SELECT count(*) FROM private_research_jobs WHERE status IN ('queued','running')").fetchone()==(5,)

def test_scheduler_releases_abandoned_job(database):
    with closing(connect(database)) as con:
        sid=scheduler.create_schedule(con,'1','research','test','continuous',now=0)
        jid,=scheduler.tick(con,now=900)
        old(con,jid)
        new,=scheduler.tick(con,now=1800)
        assert new!=jid
        assert worker.get_job(con,'1',jid)['status']=='failed'
        assert con.execute('SELECT schedule_id,status FROM private_research_jobs WHERE id=?',(new,)).fetchone()==(sid,'queued')
        assert scheduler.tick(con,now=2700)==[]

def test_two_workers_claim_once(database,monkeypatch):
    with closing(connect(database)) as con:
        jid=enqueue(con)
    barrier=Barrier(2,timeout=5)
    entered=Event(); release=Event()
    def dispatch(*args,**kwargs):
        assert not entered.is_set()
        entered.set()
        assert release.wait(5)
        return {'report':{'sources':[{'text':'mock'}]}}
    def store(con,*args):
        con.execute("INSERT INTO research_drafts VALUES('draft')")
        return 'draft'
    monkeypatch.setattr(worker,'dispatch_command',dispatch)
    monkeypatch.setattr(worker,'save_draft_locked',store)
    def run():
        with closing(connect(database)) as con:
            barrier.wait()
            result=worker.run_one(con,provider=None,fetcher=None,allow_network=True)
            if result is None:
                release.set()
            return result
    with ThreadPoolExecutor(2) as pool:
        futures=[pool.submit(run) for _ in range(2)]
        results=[f.result(timeout=10) for f in futures]
    assert results.count(jid)==1 and results.count(None)==1 and entered.is_set()
    with closing(connect(database)) as con:
        assert worker.get_job(con,'1',jid)['status']=='completed'
        assert con.execute('SELECT count(*) FROM research_drafts').fetchone()==(1,)

@pytest.mark.parametrize('external_expiration',[False,True])
def test_late_result_cannot_publish(database,monkeypatch,external_expiration):
    with closing(connect(database)) as con:
        jid=enqueue(con)
        def dispatch(*args,**kwargs):
            with closing(connect(database)) as other:
                old(other,jid)
                if external_expiration:
                    assert worker.expire_interrupted_jobs(other)==1
            return {'report':{'sources':[{'text':'mock'}]}}
        def store(*args):
            pytest.fail('Expired worker attempted to save a draft')
        monkeypatch.setattr(worker,'dispatch_command',dispatch)
        monkeypatch.setattr(worker,'save_draft_locked',store)
        assert worker.run_one(con,provider=None,fetcher=None,allow_network=True)==jid
        assert worker.get_job(con,'1',jid)['status']=='failed'
        assert con.execute('SELECT count(*) FROM research_drafts').fetchone()==(0,)

def test_inactive_schedule_rejected_before_network(database,monkeypatch):
    with closing(connect(database)) as con:
        sid=scheduler.create_schedule(con,'1','research','test','continuous',now=0)
        jid,=scheduler.tick(con,now=900)
        # Simulate a stale queued row from an older version or interrupted upgrade.
        with con:
            con.execute("UPDATE private_research_schedules SET status='paused' WHERE id=?",(sid,))
        def dispatch(*args,**kwargs):
            pytest.fail('Inactive schedule dispatched a network request')
        monkeypatch.setattr(worker,'dispatch_command',dispatch)
        assert worker.run_one(con,provider=None,fetcher=None,allow_network=True)==jid
        assert worker.get_job(con,'1',jid)['status']=='failed'

import sqlite3
from contextlib import closing
from private_ai.research.job_queue import expire_interrupted_jobs,run_one

def test_expire_only_abandoned_running_jobs():
    with closing(sqlite3.connect(":memory:")) as con:
        con.executescript("""
        CREATE TABLE private_research_jobs(id TEXT,status TEXT,updated_at TEXT);
        INSERT INTO private_research_jobs VALUES('old','running',datetime('now','-2 hours'));
        INSERT INTO private_research_jobs VALUES('recent','running',datetime('now','-5 minutes'));
        INSERT INTO private_research_jobs VALUES('queued','queued',datetime('now','-2 hours'));
        INSERT INTO private_research_jobs VALUES('done','completed',datetime('now','-2 hours'));
        """)
        assert expire_interrupted_jobs(con)==1
        assert expire_interrupted_jobs(con)==0
        assert dict(con.execute("SELECT id,status FROM private_research_jobs"))=={"old":"failed","recent":"running","queued":"queued","done":"completed"}

def test_worker_expires_abandoned_jobs_without_network():
    with closing(sqlite3.connect(":memory:")) as con:
        con.executescript("""
        CREATE TABLE private_research_jobs(id TEXT,owner_id TEXT,command TEXT,topic TEXT,status TEXT,created_at TEXT,updated_at TEXT);
        INSERT INTO private_research_jobs VALUES('old','1','research','topic','running',datetime('now','-2 hours'),datetime('now','-2 hours'));
        """)
        assert run_one(con,provider=None,fetcher=None,allow_network=True) is None
        assert con.execute("SELECT status FROM private_research_jobs").fetchone()==("failed",)

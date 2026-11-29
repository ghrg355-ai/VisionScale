import sqlite3
from contextlib import closing
import pytest
from private_ai.research.overview import research_overview

def test_overview_is_scoped_and_read_only():
    with closing(sqlite3.connect(":memory:")) as con:
        con.executescript("""
        CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);
        INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);
        CREATE TABLE main_admin_identity(account_id INTEGER);
        INSERT INTO main_admin_identity VALUES(1);
        CREATE TABLE private_research_jobs(owner_id TEXT,status TEXT);
        INSERT INTO private_research_jobs VALUES('1','queued'),('1','queued'),('1','failed'),('2','completed');
        CREATE TABLE private_research_schedules(owner_id TEXT,status TEXT);
        INSERT INTO private_research_schedules VALUES('1','paused'),('2','active');
        """)
        changes=con.total_changes
        assert research_overview(con,'1')=={"jobs":{"queued":2,"running":0,"completed":0,"failed":1},"schedules":{"active":0,"paused":1,"cancelled":0}}
        with pytest.raises(PermissionError):
            research_overview(con,'2')
        assert con.total_changes==changes
        con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
        with pytest.raises(PermissionError):
            research_overview(con,'1')

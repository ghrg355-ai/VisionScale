import sqlite3
import pytest
from security.approval_binding import schema as approval_schema, revision
from security.work_fence import schema


@pytest.fixture
def con():
    db=sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE ai_control(id INTEGER PRIMARY KEY,paused INTEGER);
        CREATE TABLE main_admin_identity(id INTEGER PRIMARY KEY,account_id INTEGER);
        CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);
        CREATE TABLE ai_admin_identity(id INTEGER PRIMARY KEY,enabled INTEGER);
        CREATE TABLE ai_admin_permissions(capability TEXT PRIMARY KEY,enabled INTEGER);
        CREATE TABLE ai_admin_approvals(id INTEGER PRIMARY KEY);
        CREATE TABLE messaging_jobs(id TEXT PRIMARY KEY,status TEXT,response TEXT,updated_at TEXT);
        CREATE TABLE private_research_jobs(id TEXT PRIMARY KEY,status TEXT,updated_at TEXT);
        CREATE TABLE private_research_schedules(id TEXT PRIMARY KEY,status TEXT);
        INSERT INTO ai_control VALUES(1,0);
        INSERT INTO main_admin_identity VALUES(1,1);
        INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);
        INSERT INTO ai_admin_identity VALUES(1,1);
        INSERT INTO ai_admin_permissions VALUES('research',1);
    """)
    with db:
        approval_schema(db)
        schema(db)
        seed(db)
    yield db
    db.close()


def seed(db):
    db.executescript("""
        INSERT INTO messaging_jobs VALUES('q','queued',NULL,NULL),('p','processing','partial',NULL),('done','completed','result',NULL);
        INSERT INTO private_research_jobs VALUES('q','queued',NULL),('r','running',NULL),('done','completed',NULL);
        INSERT INTO private_research_schedules VALUES('s','active'),('done','cancelled');
    """)


def assert_invalidated(con):
    assert dict(con.execute("SELECT id,status FROM messaging_jobs"))=={'q':'cancelled','p':'cancelled','done':'completed'}
    assert con.execute("SELECT response FROM messaging_jobs WHERE id='p'").fetchone()==(None,)
    assert dict(con.execute("SELECT id,status FROM private_research_jobs"))=={'q':'failed','r':'failed','done':'completed'}
    assert dict(con.execute("SELECT id,status FROM private_research_schedules"))=={'s':'paused','done':'cancelled'}


@pytest.mark.parametrize("statements",[
    ["UPDATE ai_admin_permissions SET enabled=0","UPDATE ai_admin_permissions SET enabled=1"],
    ["UPDATE ai_admin_identity SET enabled=0","UPDATE ai_admin_identity SET enabled=1"],
    ["UPDATE ai_control SET paused=1","UPDATE ai_control SET paused=0"],
    ["UPDATE auth_accounts SET disabled=1 WHERE id=1","UPDATE auth_accounts SET disabled=0 WHERE id=1"],
    ["DELETE FROM main_admin_identity","INSERT INTO main_admin_identity VALUES(1,1)"],
    ["DELETE FROM ai_permission_revision"],
])
def test_authority_change_cancels_work(con,statements):
    with con:
        for statement in statements:
            con.execute(statement)
    assert_invalidated(con)
    with con:
        schema(con)
    assert_invalidated(con)


def test_noop_preserves_work(con):
    before=revision(con)
    with con:
        con.execute("UPDATE ai_admin_permissions SET enabled=1")
        con.execute("UPDATE ai_control SET paused=0")
        con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=2")
        schema(con)
    assert revision(con)==before
    assert con.execute("SELECT status FROM messaging_jobs WHERE id='p'").fetchone()==('processing',)
    assert con.execute("SELECT status FROM private_research_schedules WHERE id='s'").fetchone()==('active',)


def test_rollback_preserves_work(con):
    before=revision(con)
    with pytest.raises(RuntimeError):
        with con:
            con.execute("UPDATE ai_control SET paused=1")
            raise RuntimeError("rollback")
    assert revision(con)==before
    assert con.execute("SELECT status FROM private_research_jobs WHERE id='r'").fetchone()==('running',)


def test_first_install_invalidates_legacy_work(con):
    with con:
        con.execute("DROP TRIGGER p02_invalidate_work_revision")
        schema(con)
    assert_invalidated(con)

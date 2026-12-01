import sqlite3
import pytest
from security.approval_binding import schema, revision, bind_proposal, current_binding, bind_decision, approved_binding


@pytest.fixture
def con():
    db = sqlite3.connect(':memory:')
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript('''
        CREATE TABLE ai_admin_identity(id INTEGER PRIMARY KEY,enabled INTEGER);
        CREATE TABLE ai_admin_permissions(capability TEXT PRIMARY KEY,enabled INTEGER);
        CREATE TABLE ai_admin_approvals(id INTEGER PRIMARY KEY,capability TEXT,instruction TEXT,requested_by INTEGER,reviewed_by INTEGER,status TEXT);
        CREATE TABLE ai_conversation_proposals(approval_id INTEGER PRIMARY KEY,request_id TEXT);
        INSERT INTO ai_admin_identity VALUES(1,1);
        INSERT INTO ai_admin_permissions VALUES('diagnostics',1),('research',0);
        INSERT INTO ai_admin_approvals VALUES(1,'diagnostics','Inspect',1,NULL,'pending');
    ''')
    with db:
        schema(db)
        db.execute('BEGIN' if not db.in_transaction else 'SELECT 1')
        bind_proposal(db,1)
    yield db
    db.close()


def approve(con):
    with con:
        con.execute('BEGIN IMMEDIATE')
        assert bind_decision(con,1,1)
        con.execute("UPDATE ai_admin_approvals SET reviewed_by=1,status='approved' WHERE id=1")
    assert approved_binding(con,1)


def test_valid_and_noop(con):
    approve(con)
    before = revision(con)
    with con:
        schema(con)
        con.execute('UPDATE ai_admin_identity SET enabled=1')
        con.execute("UPDATE ai_admin_permissions SET enabled=1 WHERE capability='diagnostics'")
    assert revision(con)==before
    assert approved_binding(con,1)


@pytest.mark.parametrize('table,where', [('ai_admin_identity','id=1'), ('ai_admin_permissions',"capability='diagnostics'")])
def test_disable_reenable_invalidates(con,table,where):
    approve(con)
    before = revision(con)
    with con:
        con.execute(f'UPDATE {table} SET enabled=0 WHERE {where}')
        con.execute(f'UPDATE {table} SET enabled=1 WHERE {where}')
    assert revision(con)==before+2
    assert not approved_binding(con,1)


@pytest.mark.parametrize('sql', ["UPDATE ai_admin_approvals SET instruction='Different'", "UPDATE ai_admin_approvals SET capability='research'", 'UPDATE ai_admin_approvals SET requested_by=2', "INSERT INTO ai_conversation_proposals VALUES(1,'different')"])
def test_changed_proposal_denied(con,sql):
    approve(con)
    con.execute(sql)
    assert current_binding(con,1) is None
    assert not approved_binding(con,1)


def test_unbound_legacy_and_forged_status_denied(con):
    con.execute("INSERT INTO ai_admin_approvals VALUES(2,'diagnostics','Legacy',1,1,'approved')")
    assert not approved_binding(con,2)
    con.execute("UPDATE ai_admin_approvals SET reviewed_by=1,status='approved' WHERE id=1")
    assert not approved_binding(con,1)


def test_stale_pending_cannot_be_approved(con):
    con.execute("UPDATE ai_admin_permissions SET enabled=1 WHERE capability='research'")
    assert not bind_decision(con,1,1)


def test_rollback_revision(con):
    approve(con)
    before = revision(con)
    with pytest.raises(RuntimeError):
        with con:
            con.execute('UPDATE ai_admin_identity SET enabled=0')
            raise RuntimeError('rollback')
    assert revision(con)==before and approved_binding(con,1)


def test_missing_revision_not_recreated(con):
    approve(con)
    with con:
        con.execute('DELETE FROM ai_permission_revision')
        schema(con)
    assert revision(con) is None and not approved_binding(con,1)

import sqlite3
import pytest
from security.approval_revocation import revoke_unexecuted


@pytest.fixture
def con():
    db = sqlite3.connect(':memory:')
    db.executescript('''
        CREATE TABLE ai_admin_approvals(id INTEGER PRIMARY KEY, capability TEXT, status TEXT);
        CREATE TABLE ai_admin_execution(approval_id INTEGER PRIMARY KEY);
        INSERT INTO ai_admin_approvals VALUES
            (1,'diagnostics','approved'),(2,'diagnostics','approved'),
            (3,'research','approved'),(4,'research','pending'),(5,'research','rejected');
        INSERT INTO ai_admin_execution VALUES (2);
    ''')
    yield db
    db.close()


def states(con):
    return dict(con.execute('SELECT id,status FROM ai_admin_approvals'))


def test_disable_selected_capability(con):
    with con:
        assert revoke_unexecuted(con, ['diagnostics']) == 1
    assert states(con) == {1:'rejected',2:'approved',3:'approved',4:'pending',5:'rejected'}
    assert revoke_unexecuted(con, ['diagnostics']) == 0


def test_disable_identity_or_restore(con):
    with con:
        assert revoke_unexecuted(con) == 2
    assert states(con) == {1:'rejected',2:'approved',3:'rejected',4:'pending',5:'rejected'}


def test_no_permission_withdrawn(con):
    assert revoke_unexecuted(con, []) == 0
    assert states(con)[1] == 'approved'


def test_rollback(con):
    with pytest.raises(RuntimeError):
        with con:
            revoke_unexecuted(con)
            raise RuntimeError('configuration transaction failed')
    assert states(con)[1] == 'approved'


def test_legacy_without_tables():
    with sqlite3.connect(':memory:') as con:
        assert revoke_unexecuted(con) == 0


def test_legacy_without_execution_table(con):
    con.execute('DROP TABLE ai_admin_execution')
    assert revoke_unexecuted(con) == 3
    assert states(con)[2] == 'rejected'

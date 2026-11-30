import sqlite3
import pytest
from security.private_scope import main_admin_session, is_main_admin


@pytest.fixture
def con():
    db = sqlite3.connect(':memory:')
    db.executescript('''
        CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY, username TEXT, role TEXT, disabled INTEGER);
        CREATE TABLE main_admin_identity(id INTEGER PRIMARY KEY, account_id INTEGER);
        CREATE TABLE auth_sessions(token_hash TEXT PRIMARY KEY, account_id INTEGER, expires INTEGER);
        INSERT INTO auth_accounts VALUES (1,'admin','admin',0),(2,'legacy','user',0),(3,'other','admin',0);
        INSERT INTO main_admin_identity VALUES (1,1);
        INSERT INTO auth_sessions VALUES ('valid',1,100),('legacy',2,100),('other',3,100),('expired',1,50);
    ''')
    yield db
    db.close()


@pytest.mark.parametrize('token,expected',[('valid',(1,'admin','admin')),('legacy',None),('other',None),('expired',None),('unknown',None)])
def test_session_scope(con,token,expected):
    assert main_admin_session(con,token,50)==expected


@pytest.mark.parametrize('account,expected',[(1,True),(2,False),(3,False),(4,False)])
def test_account_scope(con,account,expected):
    assert is_main_admin(con,account) is expected


def test_disabled_admin(con):
    con.execute('UPDATE auth_accounts SET disabled=1 WHERE id=1')
    assert not is_main_admin(con,1)
    assert main_admin_session(con,'valid',50) is None


def test_unbound_admin(con):
    con.execute('DELETE FROM main_admin_identity')
    assert not is_main_admin(con,1)
    assert main_admin_session(con,'valid',50) is None


def test_legacy_records_preserved(con):
    assert main_admin_session(con,'legacy',50) is None
    assert con.execute('SELECT username FROM auth_accounts WHERE id=2').fetchone()==('legacy',)
    assert con.execute("SELECT account_id FROM auth_sessions WHERE token_hash='legacy'").fetchone()==(2,)

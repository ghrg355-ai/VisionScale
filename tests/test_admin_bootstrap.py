import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from security.admin_bootstrap import bootstrap_main_admin


@pytest.fixture
def db(tmp_path):
    path = tmp_path / 'auth.db'
    with sqlite3.connect(path) as con:
        con.executescript('''
            CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL, role TEXT NOT NULL, disabled INTEGER DEFAULT 0);
            CREATE TABLE main_admin_identity(id INTEGER PRIMARY KEY CHECK(id=1),
                account_id INTEGER UNIQUE NOT NULL REFERENCES auth_accounts(id));
            CREATE TABLE auth_events(account_id INTEGER REFERENCES auth_accounts(id), event TEXT);
        ''')
    return path


def test_atomic_creation(db):
    with sqlite3.connect(db) as con:
        account = bootstrap_main_admin(con, 'test-hash')
        assert con.execute('SELECT id,username,role FROM auth_accounts').fetchone() == (account,'admin','admin')
        assert con.execute('SELECT * FROM main_admin_identity').fetchone() == (1,account)
        assert con.execute('SELECT * FROM auth_events').fetchone() == (account,'bootstrap_admin')
        assert not con.in_transaction
        with pytest.raises(RuntimeError):
            bootstrap_main_admin(con, 'replacement')
        assert con.execute('SELECT password_hash FROM auth_accounts').fetchone() == ('test-hash',)


@pytest.mark.parametrize('disabled', [0,1])
def test_legacy_admin_not_replaced(db, disabled):
    with sqlite3.connect(db) as con:
        con.execute("INSERT INTO auth_accounts VALUES (5,'legacy','old','admin',?)", (disabled,))
        con.commit()
        with pytest.raises(RuntimeError):
            bootstrap_main_admin(con, 'replacement')
        assert con.execute('SELECT id,password_hash FROM auth_accounts').fetchall() == [(5,'old')]
        assert not con.execute('SELECT * FROM main_admin_identity').fetchall()


def test_legacy_user_preserved(db):
    with sqlite3.connect(db) as con:
        con.execute("INSERT INTO auth_accounts VALUES (5,'legacy','old','user',0)")
        con.commit()
        assert bootstrap_main_admin(con, 'test-hash') == 6
        assert con.execute('SELECT id,role FROM auth_accounts ORDER BY id').fetchall() == [(5,'user'),(6,'admin')]


def test_rollback_on_audit_failure(db):
    with sqlite3.connect(db) as con:
        con.execute("CREATE TRIGGER reject_audit BEFORE INSERT ON auth_events BEGIN SELECT RAISE(ABORT,'audit failure'); END")
        with pytest.raises(sqlite3.IntegrityError):
            bootstrap_main_admin(con, 'test-hash')
        assert not con.execute('SELECT * FROM auth_accounts').fetchall()
        assert not con.execute('SELECT * FROM main_admin_identity').fetchall()


def test_clean_transaction_required(db):
    with sqlite3.connect(db) as con:
        con.execute('BEGIN')
        with pytest.raises(RuntimeError):
            bootstrap_main_admin(con, 'test-hash')
        assert con.in_transaction
        con.rollback()


def test_concurrent_bootstrap(db):
    barrier = Barrier(2)
    def run():
        with sqlite3.connect(db, timeout=5) as con:
            barrier.wait(timeout=5)
            try:
                bootstrap_main_admin(con, 'test-hash')
                return 'created'
            except RuntimeError:
                return 'denied'
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: run(), range(2))) == ['created','denied']
    with sqlite3.connect(db) as con:
        assert con.execute('SELECT COUNT(*) FROM auth_accounts').fetchone() == (1,)
        assert con.execute('SELECT COUNT(*) FROM main_admin_identity').fetchone() == (1,)

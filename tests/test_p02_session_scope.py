"""Isolated authorization and legacy singleton binding regression checks."""
import sqlite3
from contextlib import closing

import pytest

from security.private_scope import bind_legacy_main_admin, session_allows_write


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "auth.sqlite"
    with closing(sqlite3.connect(path)) as con, con:
        con.executescript("""
            CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY, username TEXT, role TEXT, disabled INTEGER);
            CREATE TABLE main_admin_identity(id INTEGER PRIMARY KEY CHECK(id=1), account_id INTEGER UNIQUE);
            CREATE TABLE auth_sessions(token_hash TEXT PRIMARY KEY, account_id INTEGER, expires INTEGER);
            INSERT INTO auth_accounts VALUES(1,'admin','admin',0),(2,'legacy','user',0);
            INSERT INTO auth_sessions VALUES('active',1,100),('legacy',2,100);
        """)
    return path


def test_unambiguous_binding(db):
    with closing(sqlite3.connect(db)) as con, con:
        bind_legacy_main_admin(con)
        bind_legacy_main_admin(con)
        assert con.execute("SELECT * FROM main_admin_identity").fetchall() == [(1, 1)]
        assert con.execute("SELECT count(*) FROM auth_accounts").fetchone() == (2,)


@pytest.mark.parametrize("disabled", [0, 1])
def test_ambiguous_legacy_admins_never_bind(db, disabled):
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("INSERT INTO auth_accounts VALUES(3,'another','admin',?)", (disabled,))
        bind_legacy_main_admin(con)
        assert con.execute("SELECT * FROM main_admin_identity").fetchall() == []
        assert con.execute("SELECT count(*) FROM auth_accounts").fetchone() == (3,)


def test_disabled_sole_admin_never_binds(db):
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
        bind_legacy_main_admin(con)
        assert con.execute("SELECT * FROM main_admin_identity").fetchall() == []


def test_existing_binding_preserved(db):
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("INSERT INTO main_admin_identity VALUES(1,1)")
        con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
        con.execute("INSERT INTO auth_accounts VALUES(3,'another','admin',0)")
        bind_legacy_main_admin(con)
        assert con.execute("SELECT * FROM main_admin_identity").fetchall() == [(1, 1)]


@pytest.mark.parametrize("token,account,now,expected", [
    ('active', 1, 99, True), ('active', 1, 100, False),
    ('active', 2, 99, False), ('legacy', 2, 99, False),
    ('missing', 1, 99, False), ('', 1, 99, False),
])
def test_transaction_session_scope(db, token, account, now, expected):
    with closing(sqlite3.connect(db)) as con:
        with con:
            bind_legacy_main_admin(con)
        with con:
            con.execute("BEGIN IMMEDIATE")
            assert session_allows_write(con, token, account, now) is expected
        assert not con.in_transaction


@pytest.mark.parametrize("sql", [
    "DELETE FROM auth_sessions WHERE token_hash='active'",
    "UPDATE auth_sessions SET expires=50 WHERE token_hash='active'",
    "UPDATE auth_accounts SET disabled=1 WHERE id=1",
    "UPDATE auth_accounts SET role='user' WHERE id=1",
    "DELETE FROM main_admin_identity",
])
def test_authority_change_before_write_lock(db, sql):
    with closing(sqlite3.connect(db)) as first, closing(sqlite3.connect(db)) as second:
        with first:
            bind_legacy_main_admin(first)
        with first:
            first.execute("BEGIN IMMEDIATE")
            assert session_allows_write(first, 'active', 1, 50)
        with second:
            second.execute(sql)
        with first:
            first.execute("BEGIN IMMEDIATE")
            assert not session_allows_write(first, 'active', 1, 50)


def test_no_transaction_rejected(db):
    with closing(sqlite3.connect(db)) as con:
        with pytest.raises(RuntimeError, match="transaction"):
            session_allows_write(con, 'active', 1, 50)

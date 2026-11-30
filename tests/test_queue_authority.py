import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from backend.repositories.queue_authority import claim, next_job, processing_allowed


@pytest.fixture
def path(tmp_path):
    path = tmp_path / 'queue.db'
    with sqlite3.connect(path) as con:
        con.executescript('''
            CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY, role TEXT, disabled INTEGER);
            CREATE TABLE main_admin_identity(id INTEGER PRIMARY KEY, account_id INTEGER);
            CREATE TABLE ai_control(id INTEGER PRIMARY KEY, paused INTEGER);
            CREATE TABLE conversations(id TEXT PRIMARY KEY, archived INTEGER);
            CREATE TABLE conversation_metadata(conversation_id TEXT PRIMARY KEY, owner_account_id INTEGER, deleted_at TEXT);
            CREATE TABLE messaging_jobs(id TEXT PRIMARY KEY, account_id INTEGER, conversation_id TEXT,
                status TEXT, attempts INTEGER, created_at TEXT, updated_at TEXT);
            INSERT INTO auth_accounts VALUES (1,'admin',0),(2,'user',0),(3,'admin',0);
            INSERT INTO main_admin_identity VALUES (1,1);
            INSERT INTO ai_control VALUES (1,0);
            INSERT INTO conversations VALUES ('c',0);
            INSERT INTO conversation_metadata VALUES ('c',1,NULL);
            INSERT INTO messaging_jobs VALUES ('job',1,'c','queued',0,'2026-01-01',NULL);
        ''')
    return path


def test_claim_once(path):
    with sqlite3.connect(path) as con:
        assert next_job(con) == (1,'job')
        assert claim(con,2,'job') == 0
        assert claim(con,1,'job') == 1
        assert claim(con,1,'job') == 0
        assert processing_allowed(con,1,'job')
        assert next_job(con) is None


@pytest.mark.parametrize('sql', [
    'UPDATE auth_accounts SET disabled=1 WHERE id=1',
    "UPDATE auth_accounts SET role='user' WHERE id=1",
    'DELETE FROM main_admin_identity',
    'UPDATE main_admin_identity SET account_id=3',
    'UPDATE ai_control SET paused=1',
    'DELETE FROM ai_control',
    'UPDATE conversations SET archived=1',
    "UPDATE conversation_metadata SET deleted_at='now'",
    'UPDATE conversation_metadata SET owner_account_id=2',
    'UPDATE conversation_metadata SET owner_account_id=NULL',
    'DELETE FROM conversation_metadata',
    'UPDATE messaging_jobs SET attempts=3',
    "UPDATE messaging_jobs SET status='cancelled'",
])
def test_deny_before_claim(path,sql):
    with sqlite3.connect(path) as con:
        con.execute(sql)
        assert next_job(con) is None
        assert claim(con,1,'job') == 0


@pytest.mark.parametrize('sql', [
    'UPDATE auth_accounts SET disabled=1 WHERE id=1',
    'UPDATE ai_control SET paused=1',
    'UPDATE conversations SET archived=1',
    "UPDATE conversation_metadata SET deleted_at='now'",
    'UPDATE conversation_metadata SET owner_account_id=2',
    "UPDATE messaging_jobs SET status='cancelled'",
])
def test_recheck_after_claim(path,sql):
    with sqlite3.connect(path) as con:
        assert claim(con,1,'job') == 1
        con.execute(sql)
        assert not processing_allowed(con,1,'job')


def test_concurrent_claim(path):
    barrier = Barrier(2)
    def run(_):
        with sqlite3.connect(path,timeout=5) as con:
            barrier.wait(timeout=5)
            return claim(con,1,'job')
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(run,range(2))) == [0,1]
    with sqlite3.connect(path) as con:
        assert con.execute('SELECT attempts FROM messaging_jobs').fetchone() == (1,)

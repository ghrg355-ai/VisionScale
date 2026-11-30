"""Replay real migrations from every supported historical ledger boundary."""
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from database.migration_manager import migrate

ROOT = Path(__file__).resolve().parents[1] / 'database/migrations'


@pytest.mark.parametrize('boundary', range(17))
def test_upgrade_from_every_boundary(tmp_path, boundary):
    root = tmp_path / 'migrations'
    root.mkdir()
    files = sorted(ROOT.glob('*.sql'))
    assert len(files) == 16
    with closing(sqlite3.connect(tmp_path / 'legacy.db')) as con:
        con.execute('PRAGMA foreign_keys=ON')
        con.executescript('''
            CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY);
            CREATE TABLE conversations(id TEXT PRIMARY KEY,title TEXT,created_at TEXT,archived INTEGER DEFAULT 0);
            CREATE TABLE communications(request_id TEXT PRIMARY KEY,prompt TEXT,response TEXT,created_at TEXT,status TEXT);
            CREATE TABLE conversation_messages(conversation_id TEXT REFERENCES conversations(id),request_id TEXT UNIQUE REFERENCES communications(request_id));
            INSERT INTO auth_accounts VALUES(1);
            INSERT INTO conversations VALUES('old','Legacy','2026-01-01',0);
            INSERT INTO communications VALUES('r','Question','Answer','2026-01-01','ok');
            INSERT INTO conversation_messages VALUES('old','r');
        ''')
        for p in files[:boundary]:
            shutil.copyfile(p, root / p.name)
        migrate(con, root)
        if boundary >= 1:
            with con:
                con.execute("UPDATE conversation_metadata SET owner_account_id=1 WHERE conversation_id='old'")
        if boundary >= 5:
            with con:
                con.execute("INSERT INTO conversation_organization(conversation_id,folder) VALUES('old','Archive')")
        before = con.execute('SELECT version,name,checksum FROM schema_migrations ORDER BY version').fetchall()
        for p in files[boundary:]:
            shutil.copyfile(p, root / p.name)
        migrate(con, root)
        migrate(con, ROOT)
        after = con.execute('SELECT version,name,checksum FROM schema_migrations ORDER BY version').fetchall()
        assert len(after) == 16
        assert after[:boundary] == before
        assert con.execute('SELECT role,content FROM conversation_message_details ORDER BY role').fetchall() == [('assistant','Answer'),('user','Question')]
        if boundary >= 1:
            assert con.execute("SELECT owner_account_id FROM conversation_metadata WHERE conversation_id='old'").fetchone() == (1,)
        if boundary >= 5:
            assert con.execute("SELECT folder FROM conversation_organization WHERE conversation_id='old'").fetchone() == ('Archive',)
        assert con.execute('PRAGMA foreign_key_check').fetchall() == []
        assert con.execute('PRAGMA integrity_check').fetchall() == [('ok',)]

import sqlite3
from contextlib import closing
from hashlib import sha256
import pytest
from database.migration_manager import migrate
from database.recovery import copy_database


def test_migration_history_gap(tmp_path):
    for i in range(1,4):
        (tmp_path/f'{i:03d}_test.sql').write_text(f'CREATE TABLE t{i}(id INTEGER);\n')
    with closing(sqlite3.connect(':memory:')) as con:
        migrate(con,tmp_path)
        with con:
            con.execute('DELETE FROM schema_migrations WHERE version=2')
            con.execute('DROP TABLE t2')
        with pytest.raises(RuntimeError,match='history has gaps'):
            migrate(con,tmp_path)
        assert con.execute('SELECT version FROM schema_migrations ORDER BY version').fetchall()==[(1,),(3,)]
        assert con.execute("SELECT name FROM sqlite_master WHERE name='t2'").fetchone() is None


@pytest.mark.parametrize('existing',[False,True])
def test_restore_revokes_service_authority(tmp_path,monkeypatch,existing):
    src=tmp_path/'source.db'
    dst=tmp_path/'restored.db'
    with closing(sqlite3.connect(src)) as con,con:
        con.executescript('CREATE TABLE auth_sessions(token TEXT); CREATE TABLE messaging_jobs(status TEXT); CREATE TABLE ai_control(id INTEGER PRIMARY KEY,paused INTEGER); INSERT INTO ai_control VALUES(1,0); CREATE TABLE ai_admin_identity(id INTEGER PRIMARY KEY,enabled INTEGER); INSERT INTO ai_admin_identity VALUES(1,1); CREATE TABLE ai_service_credentials(id INTEGER PRIMARY KEY,digest TEXT,expires INTEGER);')
        if existing:
            con.execute('INSERT INTO ai_service_credentials VALUES(1,?,9999999999)',(sha256(b'old-token').hexdigest(),))
    monkeypatch.setenv('VISION_OFFLINE_RESTORE','1')
    copy_database(src,dst,restore=True)
    with closing(sqlite3.connect(dst)) as con:
        assert con.execute('SELECT paused FROM ai_control').fetchone()==(1,)
        assert con.execute('SELECT enabled FROM ai_admin_identity').fetchone()==(0,)
        assert con.execute('SELECT digest,expires FROM ai_service_credentials').fetchone()==('0'*64,0)
    with closing(sqlite3.connect(src)) as con:
        assert con.execute('SELECT paused FROM ai_control').fetchone()==(0,)
        assert con.execute('SELECT enabled FROM ai_admin_identity').fetchone()==(1,)
        assert con.execute('SELECT count(*) FROM ai_service_credentials').fetchone()==(int(existing),)

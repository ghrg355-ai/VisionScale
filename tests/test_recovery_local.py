import sqlite3
from contextlib import closing
from hashlib import sha256
import pytest
from database.recovery import copy_database

@pytest.fixture
def source(tmp_path):
    p=tmp_path/'source.db'
    with closing(sqlite3.connect(p)) as c,c:
        c.executescript("CREATE TABLE auth_sessions(token TEXT); INSERT INTO auth_sessions VALUES('session'); CREATE TABLE messaging_jobs(status TEXT); INSERT INTO messaging_jobs VALUES('processing'); CREATE TABLE private_research_jobs(status TEXT,updated_at TEXT); INSERT INTO private_research_jobs VALUES('running',NULL),('queued',NULL); CREATE TABLE private_research_schedules(status TEXT); INSERT INTO private_research_schedules VALUES('active'); CREATE TABLE generated_documents(size INTEGER,digest TEXT,content BLOB);")
        c.execute('INSERT INTO generated_documents VALUES(?,?,?)',(3,sha256(b'abc').hexdigest(),b'abc'))
    return p

def test_restore(source,tmp_path,monkeypatch):
    backup=tmp_path/'backup.db'; restored=tmp_path/'restored.db'
    copy_database(source,backup)
    assert backup.stat().st_mode & 0o777==0o600
    monkeypatch.setenv('VISION_OFFLINE_RESTORE','1')
    copy_database(backup,restored,restore=True)
    with closing(sqlite3.connect(restored)) as c:
        assert c.execute('SELECT count(*) FROM auth_sessions').fetchone()==(0,)
        assert c.execute('SELECT status FROM messaging_jobs').fetchone()==('uncertain',)
        assert c.execute('SELECT status FROM private_research_jobs').fetchall()==[('failed',),('failed',)]
        assert c.execute('SELECT status FROM private_research_schedules').fetchone()==('paused',)
        assert c.execute('SELECT content FROM generated_documents').fetchone()==(b'abc',)
    with closing(sqlite3.connect(backup)) as c:
        assert c.execute('SELECT count(*) FROM auth_sessions').fetchone()==(1,)

def test_no_overwrite(source,tmp_path):
    dest=tmp_path/'backup.db'; dest.write_bytes(b'keep')
    with pytest.raises(FileExistsError): copy_database(source,dest)
    assert dest.read_bytes()==b'keep'

def test_confirmation(source,tmp_path,monkeypatch):
    monkeypatch.delenv('VISION_OFFLINE_RESTORE',raising=False)
    dest=tmp_path/'restored.db'
    with pytest.raises(ValueError): copy_database(source,dest,restore=True)
    assert not dest.exists()

def test_corrupt_document(source,tmp_path):
    with closing(sqlite3.connect(source)) as c,c:
        c.execute("UPDATE generated_documents SET content=X'616264'")
    dest=tmp_path/'backup.db'
    with pytest.raises(ValueError): copy_database(source,dest)
    assert not dest.exists()

def test_invalid_database(tmp_path):
    src=tmp_path/'bad.db'; src.write_bytes(b'not sqlite'); dest=tmp_path/'backup.db'
    with pytest.raises(sqlite3.DatabaseError): copy_database(src,dest)
    assert not dest.exists()

def test_restore_discards_temporary_previews(source,tmp_path,monkeypatch):
    with closing(sqlite3.connect(source)) as c,c:
        c.execute("CREATE TABLE media_previews(id TEXT PRIMARY KEY,owner TEXT,mime TEXT,data BLOB,expires REAL)")
        c.execute("INSERT INTO media_previews VALUES('preview','public:old','image/jpeg',?,9999999999)",(b'temporary',))
    backup=tmp_path/'backup.db'; restored=tmp_path/'restored.db'
    copy_database(source,backup)
    monkeypatch.setenv('VISION_OFFLINE_RESTORE','1')
    copy_database(backup,restored,restore=True)
    with closing(sqlite3.connect(restored)) as c:
        assert c.execute('SELECT count(*) FROM media_previews').fetchone()==(0,)
        assert c.execute('SELECT content FROM generated_documents').fetchone()==(b'abc',)
    with closing(sqlite3.connect(backup)) as c:
        assert c.execute('SELECT count(*) FROM media_previews').fetchone()==(1,)


def test_restore_revokes_unused_approvals(source,tmp_path,monkeypatch):
    with closing(sqlite3.connect(source)) as c,c:
        c.executescript("""
        CREATE TABLE ai_admin_approvals(id INTEGER PRIMARY KEY, capability TEXT, status TEXT);
        CREATE TABLE ai_admin_execution(approval_id INTEGER PRIMARY KEY);
        CREATE TABLE ai_admin_audit(actor TEXT,event TEXT,detail TEXT);
        CREATE TABLE ai_admin_identity(id INTEGER PRIMARY KEY, enabled INTEGER);
        CREATE TABLE ai_service_credentials(id INTEGER PRIMARY KEY,digest TEXT,expires INTEGER);
        INSERT INTO ai_admin_identity VALUES (1,1);
        INSERT INTO ai_service_credentials VALUES (1,'old',9999999999);
        INSERT INTO ai_admin_approvals VALUES (1,'diagnostics','approved'),(2,'diagnostics','approved');
        INSERT INTO ai_admin_execution VALUES (2);
        """)
    monkeypatch.setenv('VISION_OFFLINE_RESTORE','1')
    restored=tmp_path/'restored.db'
    copy_database(source,restored,restore=True)
    with closing(sqlite3.connect(restored)) as c:
        assert c.execute('SELECT id,status FROM ai_admin_approvals ORDER BY id').fetchall()==[(1,'rejected'),(2,'approved')]
        assert c.execute('SELECT enabled FROM ai_admin_identity').fetchone()==(0,)
        assert c.execute('SELECT expires FROM ai_service_credentials').fetchone()==(0,)
        assert c.execute('SELECT event FROM ai_admin_audit').fetchone()==('unused_approvals_revoked',)
    with closing(sqlite3.connect(source)) as c:
        assert c.execute('SELECT status FROM ai_admin_approvals WHERE id=1').fetchone()==('approved',)

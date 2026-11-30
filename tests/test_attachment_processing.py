import hashlib
import sqlite3
from io import BytesIO
from uuid import uuid4
from PIL import Image
import pytest
from multimedia import attachment_processing as service, processing_jobs as jobs, processing_results as results
from multimedia.processing_verification import verify_output

SPEC = dict(kind='image', operation='resize', format='png', width=16, height=8)


def png(color='red'):
    out = BytesIO()
    Image.new('RGB', (16,8), color).save(out,format='PNG')
    return out.getvalue()


@pytest.fixture
def fixture(tmp_path):
    con=sqlite3.connect(tmp_path/'db')
    con.executescript('''
    CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);
    CREATE TABLE main_admin_identity(account_id INTEGER);
    CREATE TABLE conversations(id TEXT PRIMARY KEY,archived INTEGER);
    CREATE TABLE conversation_metadata(conversation_id TEXT,owner_account_id INTEGER,deleted_at TEXT);
    CREATE TABLE attachments(id TEXT PRIMARY KEY,owner_account_id INTEGER,conversation_id TEXT,filename TEXT,size INTEGER,sha256 TEXT);
    CREATE TABLE attachment_blobs(id TEXT PRIMARY KEY,content BLOB);
    CREATE TABLE attachment_retention(id TEXT PRIMARY KEY,expires_at TEXT);
    CREATE TABLE attachment_scans(attachment_id TEXT PRIMARY KEY,owner INTEGER,digest TEXT,verdict TEXT,scanned_at TEXT);
    INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);
    INSERT INTO main_admin_identity VALUES(1);
    INSERT INTO conversations VALUES('c',0);
    INSERT INTO conversation_metadata VALUES('c',1,NULL);
    ''')
    service.schema(con)
    aid=uuid4().hex
    data=png()
    digest=hashlib.sha256(data).hexdigest()
    con.execute('INSERT INTO attachments VALUES(?,1,\'c\',\'a.png\',?,?)',(aid,len(data),digest))
    con.execute('INSERT INTO attachment_blobs VALUES(?,?)',(aid,data))
    con.execute("INSERT INTO attachment_retention VALUES(?,datetime('now','+1 day'))",(aid,))
    con.execute("INSERT INTO attachment_scans VALUES(?,1,?,'clean',CURRENT_TIMESTAMP)",(aid,digest))
    con.commit()
    yield con,aid,data
    con.close()


def claimed(fixture):
    con,aid,data=fixture
    job=service.submit(con,1,aid,SPEC)
    item=jobs.claim(con)
    assert item['id']==job
    return con,job,item['lease'],data


def test_real_verified_image_publication(fixture):
    con,job,lease,data=claimed(fixture)
    assert service.read_for_worker(con,job,lease)==('image/png',data,SPEC)
    output=png('blue')
    key=service.publish(con,job,lease,output,verify_output(output,SPEC))
    assert results.get(con,'account:1',key)==('image/png',output)
    with pytest.raises(LookupError):
        results.get(con,'account:2',key)


@pytest.mark.parametrize('sql', ["UPDATE auth_accounts SET disabled=1", "DELETE FROM main_admin_identity", "UPDATE conversation_metadata SET owner_account_id=2", "UPDATE conversation_metadata SET deleted_at=CURRENT_TIMESTAMP", "UPDATE conversations SET archived=1", "UPDATE attachment_retention SET expires_at=CURRENT_TIMESTAMP", "UPDATE attachment_scans SET verdict='blocked'", "UPDATE attachment_scans SET scanned_at=datetime('now','-2 days')", "UPDATE attachment_blobs SET content=x'00'"])
def test_unavailable_source_rolls_back_job(fixture,sql):
    con,aid,_=fixture
    con.execute(sql);con.commit()
    with pytest.raises(LookupError):
        service.submit(con,1,aid,SPEC)
    assert con.execute('SELECT count(*) FROM processing_jobs_v1').fetchone()[0]==0


def test_other_owner(fixture):
    con,aid,_=fixture
    with pytest.raises(LookupError):
        service.submit(con,2,aid,SPEC)


def test_revocation_after_claim(fixture):
    con,job,lease,data=claimed(fixture)
    con.execute('DELETE FROM attachment_scans');con.commit()
    with pytest.raises(LookupError):
        service.read_for_worker(con,job,lease)
    with pytest.raises(LookupError):
        service.publish(con,job,lease,data,verify_output(data,SPEC))
    assert con.execute('SELECT count(*) FROM processing_results_v1').fetchone()[0]==0


def test_changed_source_even_with_fresh_scan(fixture):
    con,job,lease,_=claimed(fixture)
    data=png('green');digest=hashlib.sha256(data).hexdigest()
    con.execute('UPDATE attachments SET size=?,sha256=?',(len(data),digest))
    con.execute('UPDATE attachment_blobs SET content=?',(data,))
    con.execute('UPDATE attachment_scans SET digest=?',(digest,));con.commit()
    with pytest.raises(LookupError,match='Source changed'):
        service.read_for_worker(con,job,lease)


def test_wrong_verification_and_cancel(fixture):
    con,job,lease,data=claimed(fixture)
    verification=verify_output(data,SPEC)
    with pytest.raises(ValueError,match='digest'):
        service.publish(con,job,lease,png('blue'),verification)
    with pytest.raises(ValueError,match='dimensions'):
        service.publish(con,job,lease,data,dict(verification,width=99))
    jobs.cancel(con,'account:1',job)
    with pytest.raises(LookupError):
        service.publish(con,job,lease,data,verification)


def test_unbound_job_cannot_use_attachment_service(fixture):
    con,aid,data=fixture
    job=jobs.submit(con,'account:1',aid,SPEC)
    lease=jobs.claim(con)['lease']
    with pytest.raises(LookupError):
        service.read_for_worker(con,job,lease)
    with pytest.raises(LookupError):
        service.publish(con,job,lease,data,verify_output(data,SPEC))

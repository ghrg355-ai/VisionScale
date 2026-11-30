import sqlite3
from uuid import uuid4
import pytest
from multimedia import processing_jobs as jobs

SPEC = dict(kind="image", operation="resize", format="png", width=16, height=16)

@pytest.fixture
def db(tmp_path):
    con = sqlite3.connect(tmp_path / "jobs.db")
    jobs.schema(con)
    con.commit()
    yield con
    con.close()


def submit(db, owner="a"):
    return jobs.submit(db,owner,uuid4().hex,SPEC)


def test_owner_isolation(db):
    job=submit(db)
    assert jobs.get(db,"a",job)["state"] == "queued"
    with pytest.raises(LookupError):
        jobs.get(db,"b",job)
    with pytest.raises(LookupError):
        jobs.cancel(db,"b",job)


def test_claim_and_finish(db):
    job=submit(db)
    claim=jobs.claim(db)
    assert claim["id"] == job
    assert jobs.claim(db) is None
    assert "lease" not in jobs.get(db,"a",job)
    with pytest.raises(LookupError):
        jobs.finish(db,job,"0"*64,uuid4().hex)
    result=uuid4().hex
    jobs.finish(db,job,claim["lease"],result)
    assert jobs.get(db,"a",job)["result_id"] == result
    with pytest.raises(LookupError):
        jobs.finish(db,job,claim["lease"],result)


def test_cancel_prevents_late_result(db):
    job=submit(db)
    claim=jobs.claim(db)
    jobs.cancel(db,"a",job)
    with pytest.raises(LookupError):
        jobs.finish(db,job,claim["lease"],uuid4().hex)
    assert jobs.get(db,"a",job)["state"] == "cancelled"


def test_cancel_queued(db):
    job=submit(db)
    jobs.cancel(db,"a",job)
    assert jobs.claim(db) is None


def test_owner_quota(db):
    ids=[submit(db) for _ in range(3)]
    with pytest.raises(ValueError,match="Owner capacity"):
        submit(db)
    jobs.cancel(db,"a",ids[0])
    submit(db)


def test_global_quota(db):
    for i in range(32):
        submit(db,str(i))
    with pytest.raises(ValueError,match="Global capacity"):
        submit(db,"extra")


def test_failure_releases_quota(db):
    job=submit(db)
    claim=jobs.claim(db)
    jobs.finish(db,job,claim["lease"])
    assert jobs.get(db,"a",job)["state"] == "failed"


def test_reject_unvalidated_request(db):
    with pytest.raises(ValueError):
        jobs.submit(db,"a",uuid4().hex,dict(SPEC,execution_authorized=True))

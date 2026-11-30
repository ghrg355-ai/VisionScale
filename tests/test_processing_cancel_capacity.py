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
    return jobs.submit(db, owner, uuid4().hex, SPEC)


def test_cancelled_running_counts_until_acknowledged(db):
    ids = [submit(db) for _ in range(3)]
    claim = jobs.claim(db)
    assert claim["id"] == ids[0]
    jobs.cancel(db, "a", ids[0])
    with pytest.raises(ValueError, match="Owner capacity"):
        submit(db)
    with pytest.raises(LookupError):
        jobs.finish(db, ids[0], claim["lease"], uuid4().hex)
    with pytest.raises(LookupError):
        jobs.acknowledge_cancelled(db, ids[0], "0"*64)
    jobs.acknowledge_cancelled(db, ids[0], claim["lease"])
    assert jobs.get(db, "a", ids[0])["result_id"] is None
    assert jobs.get(db, "a", ids[0])["state"] == "cancelled"
    submit(db)
    with pytest.raises(LookupError):
        jobs.acknowledge_cancelled(db, ids[0], claim["lease"])


def test_global_capacity_retained(db):
    ids = [submit(db, str(i)) for i in range(32)]
    claim = jobs.claim(db)
    jobs.cancel(db, "0", ids[0])
    with pytest.raises(ValueError, match="Global capacity"):
        submit(db, "extra")
    jobs.acknowledge_cancelled(db, ids[0], claim["lease"])
    submit(db, "extra")


def test_queued_cancellation_releases_capacity(db):
    ids = [submit(db) for _ in range(3)]
    jobs.cancel(db, "a", ids[0])
    submit(db)


def test_active_job_cannot_be_acknowledged(db):
    job = submit(db)
    claim = jobs.claim(db)
    with pytest.raises(LookupError):
        jobs.acknowledge_cancelled(db, job, claim["lease"])
    jobs.finish(db, job, claim["lease"])

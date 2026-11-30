import sqlite3
from uuid import uuid4
import pytest
from multimedia import processing_jobs as jobs, processing_results as results

SPEC = dict(kind="image", operation="resize", format="png", width=16, height=16)


@pytest.fixture
def db(tmp_path):
    con = sqlite3.connect(tmp_path / "jobs.db")
    jobs.schema(con)
    results.schema(con)
    con.commit()
    yield con
    con.close()


def claim(db, owner="a"):
    job = jobs.submit(db, owner, uuid4().hex, SPEC)
    item = jobs.claim(db)
    assert item["id"] == job
    return job, item["lease"]


def test_publish_and_owner_scope(db):
    job, lease = claim(db)
    key = results.publish(db, job, lease, "image/png", b"verified fixture")
    assert jobs.get(db, "a", job)["result_id"] == key
    assert results.get(db, "a", key) == ("image/png", b"verified fixture")
    with pytest.raises(LookupError):
        results.get(db, "b", key)
    with pytest.raises(LookupError):
        results.publish(db, job, lease, "image/png", b"duplicate")


def test_cancel_rejects_publication(db):
    job, lease = claim(db)
    jobs.cancel(db, "a", job)
    with pytest.raises(LookupError):
        results.publish(db, job, lease, "image/png", b"late")
    assert db.execute("SELECT count(*) FROM processing_results_v1").fetchone()[0] == 0


@pytest.mark.parametrize("mime,data", [("video/mp4", b"x"), ("image/png", b""), ("image/png", "x")])
def test_invalid_result(db, mime, data):
    job, lease = claim(db)
    with pytest.raises(ValueError):
        results.publish(db, job, lease, mime, data)
    assert jobs.get(db, "a", job)["state"] == "running"


def test_wrong_lease(db):
    job, lease = claim(db)
    with pytest.raises(LookupError):
        results.publish(db, job, "0"*64, "image/png", b"x")


@pytest.mark.parametrize("limit,owner", [("MAX_OWNER", "a"), ("MAX_TOTAL", "b")])
def test_quota_atomic(db, monkeypatch, limit, owner):
    monkeypatch.setattr(results, limit, 3)
    job, lease = claim(db)
    results.publish(db, job, lease, "image/png", b"123")
    other, token = claim(db, owner)
    with pytest.raises(ValueError, match="capacity"):
        results.publish(db, other, token, "image/png", b"4")
    assert jobs.get(db, owner, other)["state"] == "running"
    assert db.execute("SELECT count(*) FROM processing_results_v1").fetchone()[0] == 1


def test_expiry_and_cleanup(db, monkeypatch):
    monkeypatch.setattr(results.time, "time", lambda: 1000)
    job, lease = claim(db)
    key = results.publish(db, job, lease, "image/png", b"x")
    monkeypatch.setattr(results.time, "time", lambda: 1000 + results.TTL)
    with pytest.raises(LookupError):
        results.get(db, "a", key)
    assert results.cleanup(db) == 1


def test_atomic_rollback_on_failed_state_update(db):
    job, lease = claim(db)
    db.execute("CREATE TRIGGER reject_done BEFORE UPDATE ON processing_jobs_v1 WHEN NEW.state='done' BEGIN SELECT RAISE(ABORT,'test'); END")
    db.commit()
    with pytest.raises(sqlite3.IntegrityError):
        results.publish(db, job, lease, "image/png", b"x")
    assert db.execute("SELECT count(*) FROM processing_results_v1").fetchone()[0] == 0
    assert jobs.get(db, "a", job)["state"] == "running"

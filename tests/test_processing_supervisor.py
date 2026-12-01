from types import SimpleNamespace
import pytest
from multimedia import processing_supervisor as supervisor, processing_jobs as jobs, attachment_processing as attachments
from tests.test_attachment_processing import fixture, claimed, SPEC

IMAGE = 'sha256:' + 'a'*64


def fake_docker(monkeypatch, names=''):
    monkeypatch.setattr(supervisor.subprocess, 'run', lambda *a, **k: SimpleNamespace(stdout=names))


def test_recover_only_bound_claims(fixture, monkeypatch):
    con, job, lease, _ = claimed(fixture)
    other = jobs.submit(con, 'other', 'a'*32, SPEC)
    jobs.claim(con)
    name = 'vision-processing-' + 'a'*32
    fake_docker(monkeypatch, name+'\n')
    removed = []
    monkeypatch.setattr(supervisor, 'ensure_removed', removed.append)
    supervisor.recover(con)
    assert removed == [name]
    assert jobs.get(con, 'account:1', job)['state'] == 'failed'
    assert jobs.get(con, 'other', other)['state'] == 'running'


def test_cleanup_failure_preserves_reservation(fixture, monkeypatch):
    con, job, lease, _ = claimed(fixture)
    fake_docker(monkeypatch, 'vision-processing-'+'a'*32)
    def fail(name):
        raise RuntimeError('cleanup failed')
    monkeypatch.setattr(supervisor, 'ensure_removed', fail)
    with pytest.raises(RuntimeError):
        supervisor.recover(con)
    assert jobs.get(con, 'account:1', job)['state'] == 'running'


def test_cancelled_lease_released_after_recovery(fixture, monkeypatch):
    con, job, lease, _ = claimed(fixture)
    jobs.cancel(con, 'account:1', job)
    fake_docker(monkeypatch)
    supervisor.recover(con)
    assert con.execute('SELECT state,lease FROM processing_jobs_v1 WHERE id=?',(job,)).fetchone() == ('cancelled', None)


def test_run_once_claims_only_bound(fixture, monkeypatch, tmp_path):
    con, aid, _ = fixture
    other = jobs.submit(con, 'other', 'a'*32, SPEC)
    job = attachments.submit(con, 1, aid, SPEC)
    fake_docker(monkeypatch)
    def execute(db, key, lease, *, image):
        assert key == job
        jobs.finish(db,key,lease)
        return 'test'
    monkeypatch.setattr(supervisor, 'execute_claim', execute)
    assert supervisor.run_once(con,tmp_path,image=IMAGE) == 'test'
    assert jobs.get(con,'other',other)['state'] == 'queued'


def test_exclusive_lock(tmp_path):
    with supervisor.exclusive(tmp_path):
        with pytest.raises(BlockingIOError):
            with supervisor.exclusive(tmp_path):
                pass


def test_failed_execution_reconciled(fixture, monkeypatch,tmp_path):
    con, aid, _ = fixture
    job = attachments.submit(con,1,aid,SPEC)
    fake_docker(monkeypatch)
    def fail(*a,**k):
        raise ValueError('bad output')
    monkeypatch.setattr(supervisor,'execute_claim',fail)
    with pytest.raises(ValueError,match='bad output'):
        supervisor.run_once(con,tmp_path,image=IMAGE)
    assert jobs.get(con,'account:1',job)['state']=='failed'

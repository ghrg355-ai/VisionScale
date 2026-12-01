import hashlib
import json
import subprocess
import sys
from io import BytesIO
from PIL import Image
import pytest
from multimedia import image_dispatch as dispatch
from tests.test_attachment_processing import fixture, claimed, SPEC
from multimedia import processing_jobs as jobs, processing_results as results

IMAGE = 'sha256:' + 'a'*64


def real_runner(commands):
    def run(command, payload, timeout, limit):
        commands.append(command)
        assert '--network' in command and command[command.index('--network')+1] == 'none'
        assert '--read-only' in command and '--mount' not in command and '-v' not in command
        assert '--cap-drop' in command and '--memory' in command
        return dispatch_runner([sys.executable, '-m', 'workers.processing_image', command[-1]], payload, timeout, limit)
    return run


dispatch_runner = dispatch.bounded_run


def test_real_process_publication(fixture, monkeypatch):
    con, job, lease, _ = claimed(fixture)
    commands, removed = [], []
    monkeypatch.setattr(dispatch, 'bounded_run', real_runner(commands))
    monkeypatch.setattr(dispatch, 'ensure_removed', removed.append)
    key = dispatch.execute_claim(con, job, lease, image=IMAGE)
    mime, data = results.get(con, 'account:1', key)
    with Image.open(BytesIO(data)) as im:
        assert im.size == (16, 8)
    assert mime == 'image/png'
    assert [c[-1] for c in commands] == ['transform', 'verify']
    assert len(set(removed)) == 2


def test_unpinned_image_rejected(fixture):
    con, job, lease, _ = claimed(fixture)
    with pytest.raises(ValueError, match='Pinned'):
        dispatch.execute_claim(con, job, lease, image='latest')


def test_cleanup_failure_prevents_publication(fixture, monkeypatch):
    con, job, lease, data = claimed(fixture)
    monkeypatch.setattr(dispatch, 'bounded_run', lambda *a, **k: data)
    def fail(name):
        raise RuntimeError('cleanup failed')
    monkeypatch.setattr(dispatch, 'ensure_removed', fail)
    with pytest.raises(RuntimeError, match='cleanup'):
        dispatch.execute_claim(con, job, lease, image=IMAGE)
    assert jobs.get(con, 'account:1', job)['state'] == 'running'


def test_bad_verifier_digest(fixture, monkeypatch):
    con, job, lease, data = claimed(fixture)
    monkeypatch.setattr(dispatch, 'bounded_run', lambda cmd, *a, **k: data if cmd[-1]=='transform' else b'{}')
    monkeypatch.setattr(dispatch, 'ensure_removed', lambda name: None)
    with pytest.raises(ValueError, match='verification mismatch'):
        dispatch.execute_claim(con, job, lease, image=IMAGE)
    assert con.execute('SELECT count(*) FROM processing_results_v1').fetchone()[0] == 0


def test_cancel_during_transform(fixture, monkeypatch):
    con, job, lease, data = claimed(fixture)
    def run(cmd, *a, **k):
        if cmd[-1]=='transform':
            jobs.cancel(con, 'account:1', job)
            return data
        return json.dumps(dict(mime='image/png', sha256=hashlib.sha256(data).hexdigest(), size=len(data), width=16, height=8)).encode()
    monkeypatch.setattr(dispatch, 'bounded_run', run)
    monkeypatch.setattr(dispatch, 'ensure_removed', lambda name: None)
    with pytest.raises(LookupError):
        dispatch.execute_claim(con, job, lease, image=IMAGE)
    assert jobs.get(con, 'account:1', job)['state'] == 'cancelled'

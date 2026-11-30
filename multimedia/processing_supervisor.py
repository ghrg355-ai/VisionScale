"""Single trusted Linux host supervisor; all dispatchers must share this lock."""
import fcntl
import os
import re
import secrets
import subprocess
from contextlib import contextmanager
from backend.services.media_container_cleanup import ensure_removed
from .image_dispatch import execute_claim


@contextmanager
def exclusive(lock_directory):
    fd = os.open(os.path.join(lock_directory, 'processing-supervisor.lock'),
                 os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def recover(con):
    """Only under exclusive lock, with no other processing dispatchers running."""
    found = subprocess.run(['docker', 'ps', '-a', '--filter', 'name=^/vision-processing-',
                            '--format', '{{.Names}}'], check=True, capture_output=True,
                           text=True, timeout=15).stdout.splitlines()
    for name in found:
        if not re.fullmatch(r'vision-processing-[0-9a-f]{32}', name):
            raise RuntimeError('Unexpected processing container name')
        ensure_removed(name)
    with con:
        con.execute('BEGIN IMMEDIATE')
        con.execute("""UPDATE processing_jobs_v1 SET state=CASE WHEN state='running' THEN 'failed' ELSE state END, lease=NULL
            WHERE lease IS NOT NULL AND state IN ('running','cancelled')
            AND id IN (SELECT job_id FROM processing_attachment_bindings_v1)""")


def claim_bound(con):
    with con:
        con.execute('BEGIN IMMEDIATE')
        row = con.execute("""SELECT j.id FROM processing_jobs_v1 j JOIN processing_attachment_bindings_v1 b ON b.job_id=j.id
            WHERE j.state='queued' ORDER BY j.rowid LIMIT 1""").fetchone()
        if row is None:
            return None
        lease = secrets.token_hex(32)
        con.execute("UPDATE processing_jobs_v1 SET state='running',lease=? WHERE id=?", (lease,row[0]))
    return row[0], lease


def run_once(con, lock_directory, *, image):
    if type(image) is not str or not re.fullmatch(r'sha256:[0-9a-f]{64}', image):
        raise ValueError('Pinned local image ID required')
    with exclusive(lock_directory):
        recover(con)
        item = claim_bound(con)
        if item is None:
            return None
        try:
            return execute_claim(con, *item, image=image)
        except Exception:
            recover(con)
            raise

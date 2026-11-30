"""Persistent job state primitive. Callers must resolve authenticated owners server-side.
Worker methods are private service operations; this module does not authorize execution.
"""
import json
import secrets
from uuid import UUID, uuid4
from .processing_contract import validate_request


def _key(value):
    if type(value) is not str or len(value) != 32:
        raise ValueError("Invalid identifier")
    if UUID(value).hex != value:
        raise ValueError("Invalid identifier")
    return value


def _owner(value):
    if type(value) is not str or not 1 <= len(value) <= 128:
        raise ValueError("Invalid owner")
    return value


def schema(con):
    con.execute("""CREATE TABLE IF NOT EXISTS processing_jobs_v1 (
        id TEXT PRIMARY KEY, owner TEXT NOT NULL, source_id TEXT NOT NULL,
        spec TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('queued','running','done','failed','cancelled')),
        lease TEXT, result_id TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    con.execute("CREATE INDEX IF NOT EXISTS processing_jobs_v1_owner ON processing_jobs_v1(owner,state)")
    con.execute("CREATE INDEX IF NOT EXISTS processing_jobs_v1_state ON processing_jobs_v1(state)")


def submit(con, owner, source_id, request, *, bind_source=None):
    owner, source_id = _owner(owner), _key(source_id)
    spec = validate_request(request)
    spec.pop("execution_authorized")
    job = uuid4().hex
    with con:
        con.execute("BEGIN IMMEDIATE")
        active = "(state IN ('queued','running') OR (state='cancelled' AND lease IS NOT NULL))"
        if con.execute("SELECT count(*) FROM processing_jobs_v1 WHERE owner=? AND " + active, (owner,)).fetchone()[0] >= 3:
            raise ValueError("Owner capacity exceeded")
        if con.execute("SELECT count(*) FROM processing_jobs_v1 WHERE " + active).fetchone()[0] >= 32:
            raise ValueError("Global capacity exceeded")
        con.execute("INSERT INTO processing_jobs_v1(id,owner,source_id,spec,state) VALUES(?,?,?,?,'queued')", (job,owner,source_id,json.dumps(spec)))
        if bind_source is not None:
            bind_source(con, job, owner, source_id, spec)
    return job


def get(con, owner, job):
    row = con.execute("SELECT id,source_id,spec,state,result_id FROM processing_jobs_v1 WHERE owner=? AND id=?", (_owner(owner),_key(job))).fetchone()
    if row is None:
        raise LookupError("Job unavailable")
    return dict(id=row[0], source_id=row[1], request=json.loads(row[2]), state=row[3], result_id=row[4])


def cancel(con, owner, job):
    with con:
        cur = con.execute("UPDATE processing_jobs_v1 SET state='cancelled' WHERE owner=? AND id=? AND state IN ('queued','running')", (_owner(owner),_key(job)))
        if cur.rowcount != 1:
            raise LookupError("Job unavailable or not cancellable")


def claim(con):
    with con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT id,owner,source_id,spec FROM processing_jobs_v1 WHERE state='queued' ORDER BY rowid LIMIT 1").fetchone()
        if row is None:
            return None
        lease = secrets.token_hex(32)
        con.execute("UPDATE processing_jobs_v1 SET state='running',lease=? WHERE id=?", (lease,row[0]))
    return dict(id=row[0],owner=row[1],source_id=row[2],request=json.loads(row[3]),lease=lease)


def finish(con, job, lease, result_id=None):
    if type(lease) is not str or len(lease) != 64:
        raise ValueError("Invalid lease")
    if result_id is not None:
        _key(result_id)
    with con:
        cur = con.execute("UPDATE processing_jobs_v1 SET state=?,result_id=?,lease=NULL WHERE id=? AND lease=? AND state='running'", ("done" if result_id else "failed",result_id,_key(job),lease))
        if cur.rowcount != 1:
            raise LookupError("Job no longer claimable")


def acknowledge_cancelled(con, job, lease):
    """Private worker only: call after execution has stopped and output was discarded."""
    if type(lease) is not str or len(lease) != 64:
        raise ValueError("Invalid lease")
    with con:
        cur = con.execute("UPDATE processing_jobs_v1 SET lease=NULL WHERE id=? AND lease=? AND state='cancelled'", (_key(job),lease))
        if cur.rowcount != 1:
            raise LookupError("Cancelled lease unavailable")

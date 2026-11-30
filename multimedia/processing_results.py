"""Private result publication after isolated output verification, never an HTTP upload handler."""
import json
import time
from uuid import uuid4
from .processing_jobs import _key, _owner
from .processing_contract import validate_request

MAX_ITEM = 64 * 1024 * 1024
MAX_OWNER = 128 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
TTL = 3600


def schema(con):
    con.execute("""CREATE TABLE IF NOT EXISTS processing_results_v1 (
        id TEXT PRIMARY KEY, job_id TEXT NOT NULL UNIQUE, owner TEXT NOT NULL,
        mime TEXT NOT NULL, data BLOB NOT NULL, expires REAL NOT NULL)""")
    con.execute("CREATE INDEX IF NOT EXISTS processing_results_v1_owner ON processing_results_v1(owner)")
    con.execute("CREATE INDEX IF NOT EXISTS processing_results_v1_expiry ON processing_results_v1(expires)")


def publish(con, job, lease, mime, data, *, check_source=None):
    """Caller must authenticate the worker and independently verify output before publication."""
    job = _key(job)
    if type(lease) is not str or len(lease) != 64 or type(data) is not bytes or not 0 < len(data) <= MAX_ITEM:
        raise ValueError("Invalid result")
    now = time.time()
    key = uuid4().hex
    with con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT owner,spec FROM processing_jobs_v1 WHERE id=? AND lease=? AND state='running'", (job,lease)).fetchone()
        if row is None:
            raise LookupError("Job unavailable")
        owner, raw = row
        spec = validate_request(json.loads(raw))
        if mime != spec["kind"] + "/" + spec["format"]:
            raise ValueError("Result format mismatch")
        if check_source is not None:
            check_source(con, job, owner, spec)
        con.execute("DELETE FROM processing_results_v1 WHERE expires<=?", (now,))
        used = con.execute("SELECT coalesce(sum(length(data)),0) FROM processing_results_v1 WHERE owner=?", (owner,)).fetchone()[0]
        total = con.execute("SELECT coalesce(sum(length(data)),0) FROM processing_results_v1").fetchone()[0]
        if used + len(data) > MAX_OWNER or total + len(data) > MAX_TOTAL:
            raise ValueError("Result storage capacity exceeded")
        con.execute("INSERT INTO processing_results_v1 VALUES (?,?,?,?,?,?)", (key,job,owner,mime,data,now+TTL))
        cur = con.execute("UPDATE processing_jobs_v1 SET state='done',result_id=?,lease=NULL WHERE id=? AND lease=? AND state='running'", (key,job,lease))
        if cur.rowcount != 1:
            raise LookupError("Job unavailable")
    return key


def get(con, owner, key):
    row = con.execute("""SELECT r.mime,r.data FROM processing_results_v1 r JOIN processing_jobs_v1 j
        ON j.id=r.job_id AND j.result_id=r.id AND j.owner=r.owner AND j.state='done'
        WHERE r.owner=? AND r.id=? AND r.expires>?""", (_owner(owner),_key(key),time.time())).fetchone()
    if row is None:
        raise LookupError("Result unavailable")
    return row


def cleanup(con):
    with con:
        return con.execute("DELETE FROM processing_results_v1 WHERE expires<=?", (time.time(),)).rowcount

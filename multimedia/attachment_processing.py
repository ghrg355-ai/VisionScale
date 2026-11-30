"""Admin image attachment binding. Private service only; no HTTP or worker launcher."""
import hashlib
import json
from pathlib import PurePath
from io import BytesIO
from . import processing_jobs as jobs, processing_results as results
from .processing_contract import validate_request
from backend.services.media_signature import screen_signature

MAX_SOURCE = 5 * 1024 * 1024
MIMES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def schema(con):
    jobs.schema(con)
    results.schema(con)
    con.execute("""CREATE TABLE IF NOT EXISTS processing_attachment_bindings_v1 (
        job_id TEXT PRIMARY KEY REFERENCES processing_jobs_v1(id),
        digest TEXT NOT NULL, mime TEXT NOT NULL)""")


def _uid(owner):
    if type(owner) is not str or not owner.startswith("account:"):
        raise LookupError("Source unavailable")
    suffix = owner[8:]
    if not suffix.isascii() or not suffix.isdecimal() or len(suffix) > 19:
        raise LookupError("Source unavailable")
    uid = int(suffix)
    if not 0 < uid <= 2**63-1 or str(uid) != suffix:
        raise LookupError("Source unavailable")
    return uid


def _source(con, owner, aid):
    uid = _uid(owner)
    jobs._key(aid)
    row = con.execute("""SELECT a.filename,a.size,a.sha256,b.content FROM attachments a
        JOIN attachment_blobs b ON b.id=a.id
        JOIN attachment_retention r ON r.id=a.id
        JOIN conversation_metadata m ON m.conversation_id=a.conversation_id
        JOIN conversations c ON c.id=a.conversation_id
        JOIN auth_accounts u ON u.id=a.owner_account_id
        JOIN main_admin_identity ma ON ma.account_id=u.id
        JOIN attachment_scans s ON s.attachment_id=a.id AND s.owner=u.id AND s.digest=a.sha256
        WHERE a.id=? AND a.owner_account_id=? AND m.owner_account_id=u.id
        AND u.role='admin' AND u.disabled=0 AND m.deleted_at IS NULL AND c.archived=0
        AND r.expires_at>CURRENT_TIMESTAMP AND s.verdict='clean'
        AND s.scanned_at>datetime('now','-24 hours')
        AND a.size BETWEEN 1 AND ? AND length(b.content)=a.size""", (aid, uid, MAX_SOURCE)).fetchone()
    if row is None:
        raise LookupError("Source unavailable")
    filename, size, digest, data = row
    mime = MIMES.get(PurePath(filename).suffix.lower())
    if mime is None or type(data) is not bytes or hashlib.sha256(data).hexdigest() != digest:
        raise LookupError("Source unavailable")
    screen_signature(BytesIO(data), mime)
    return digest, mime, data


def submit(con, uid, aid, request):
    if type(uid) is not int or not 0 < uid <= 2**63-1:
        raise LookupError("Source unavailable")
    spec = validate_request(request)
    if spec["kind"] != "image" or spec["operation"] == "background_remove":
        raise ValueError("Operation unavailable in attachment processing")
    def bind(db, job, owner, source_id, spec):
        digest, mime, _ = _source(db, owner, source_id)
        db.execute("INSERT INTO processing_attachment_bindings_v1 VALUES (?,?,?)", (job,digest,mime))
    return jobs.submit(con, "account:" + str(uid), aid, request, bind_source=bind)


def _bound_source(con, job, owner):
    row = con.execute("""SELECT j.source_id,b.digest,b.mime FROM processing_jobs_v1 j
        JOIN processing_attachment_bindings_v1 b ON b.job_id=j.id WHERE j.id=? AND j.owner=?""", (job,owner)).fetchone()
    if row is None:
        raise LookupError("Source unavailable")
    digest, mime, data = _source(con,owner,row[0])
    if (digest,mime) != row[1:]:
        raise LookupError("Source changed")
    return mime, data


def read_for_worker(con, job, lease):
    """Return immutable bytes and validated spec for a live, private worker lease."""
    row = con.execute("SELECT owner,spec FROM processing_jobs_v1 WHERE id=? AND lease=? AND state='running'", (jobs._key(job),lease)).fetchone()
    if row is None:
        raise LookupError("Job unavailable")
    mime, data = _bound_source(con,job,row[0])
    spec = json.loads(row[1])
    validate_request(spec)
    return mime, data, spec


def publish(con, job, lease, data, verification):
    """Trusted host only: verification must originate from a separate isolated decoder."""
    if type(data) is not bytes or type(verification) is not dict:
        raise ValueError("Invalid verification")
    if verification.get("sha256") != hashlib.sha256(data).hexdigest() or verification.get("size") != len(data):
        raise ValueError("Verification digest mismatch")
    def check(db, job, owner, spec):
        _bound_source(db,job,owner)
        if spec["kind"] != "image" or verification.get("width") != spec["width"] or verification.get("height") != spec["height"]:
            raise ValueError("Verification dimensions mismatch")
    return results.publish(con,job,lease,verification.get("mime"),data,check_source=check)

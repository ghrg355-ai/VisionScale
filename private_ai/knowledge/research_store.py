"""Owner-scoped draft storage. Callers must authenticate the owner separately."""
import json
from hashlib import sha256
from uuid import uuid4

from private_ai.research.verification_report import build_verification_report


def _identifier(value):
    if (not isinstance(value, str) or not 1 <= len(value) <= 128
            or value != value.strip() or any(ord(c) < 32 for c in value)):
        raise ValueError("Invalid identifier")
    return value


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)


def _digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def save_draft(con, owner_id, question, sources, proposals):
    """Persist only a freshly rebuilt, unverified report and its source snapshot."""
    owner_id = _identifier(owner_id)
    if con.in_transaction:
        raise RuntimeError("Draft storage requires a clean connection")
    if con.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise RuntimeError("Foreign keys must be enabled")
    with con:
        con.execute("BEGIN IMMEDIATE")
        return save_draft_locked(con, owner_id, question, sources, proposals)


def save_draft_locked(con, owner_id, question, sources, proposals):
    """Internal transaction participant. Caller owns authorization and commit."""
    owner_id = _identifier(owner_id)
    if not con.in_transaction or con.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise RuntimeError("Active foreign-key-enabled transaction required")
    report = build_verification_report(question, sources, proposals)
    if any(not 1 <= s["reference"] <= 10 for s in sources):
        raise ValueError("Source reference outside storage range")
    payload = _canonical(report)
    if len(payload) > 4000000:
        raise ValueError("Report exceeds storage limit")
    fingerprint = report["report_sha256"]
    existing = con.execute(
        "SELECT id FROM research_drafts WHERE owner_id=? AND report_sha256=?",
        (owner_id, fingerprint)).fetchone()
    if existing:
        if get_draft(con, owner_id, existing[0])["report"] != report:
            raise ValueError("Stored draft integrity mismatch")
        return existing[0]
    draft_id = uuid4().hex
    con.execute(
        "INSERT INTO research_drafts(id,owner_id,question,report_json,report_sha256) "
        "VALUES(?,?,?,?,?)", (draft_id, owner_id, report["question"], payload, fingerprint))
    con.executemany(
        "INSERT INTO research_draft_sources(draft_id,owner_id,reference,url,title,"
        "source_text,exact_source_sha256) VALUES(?,?,?,?,?,?,?)",
        [(draft_id, owner_id, s["reference"], s["url"], s.get("title", ""),
          s["text"], _digest(s["text"])) for s in sources])
    return draft_id


def get_draft(con, owner_id, draft_id):
    """Return an owner-scoped draft, or None; reject damaged report records."""
    owner_id, draft_id = _identifier(owner_id), _identifier(draft_id)
    row = con.execute(
        "SELECT question,report_json,report_sha256,status,created_at "
        "FROM research_drafts WHERE owner_id=? AND id=?", (owner_id, draft_id)).fetchone()
    if row is None:
        return None
    question, payload, fingerprint, status, created_at = row
    report = json.loads(payload)
    if not isinstance(report, dict):
        raise ValueError("Stored report integrity mismatch")
    embedded = report.pop("report_sha256", None)
    if (embedded != fingerprint or _digest(_canonical(report)) != fingerprint
            or report.get("question") != question
            or report.get("status") != "awaiting_review"
            or report.get("verification") != "unverified"
            or report.get("trusted") is not False
            or report.get("approval_required") is not True
            or report.get("eligible_for_knowledge_promotion") is not False
            or report.get("eligible_for_skill_installation") is not False):
        raise ValueError("Stored report integrity mismatch")
    report["report_sha256"] = fingerprint
    return {"id": draft_id, "status": status, "created_at": created_at, "report": report}

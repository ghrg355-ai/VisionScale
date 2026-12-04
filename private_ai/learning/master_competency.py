"""Admin-reported learning evidence, not executable skill authority or mastery."""
import re
from datetime import date, datetime, timezone
from uuid import uuid4

PERSONALITY_IDS = frozenset({"male", "female"})
MAX_RECORDS = 1000


def _active_admin(con, owner):
    # Same singleton-admin predicate as private_ai.research.job_queue.active_admin.
    if type(owner) is not str or not owner or len(owner) > 128:
        raise PermissionError("Administrator required")
    if not con.execute(
        "SELECT 1 FROM auth_accounts a JOIN main_admin_identity m ON m.account_id=a.id "
        "WHERE CAST(a.id AS TEXT)=? AND a.role='admin' AND a.disabled=0", (owner,)
    ).fetchone():
        raise PermissionError("Administrator required")


def _identity(personality, skill):
    if type(personality) is not str or personality not in PERSONALITY_IDS:
        raise ValueError("Unknown personality")
    if type(skill) is not str or not re.fullmatch(r"AI-(?:[0-9]{3}|1000)", skill):
        raise ValueError("Unknown skill")
    if not 1 <= int(skill[3:]) <= 1000:
        raise ValueError("Unknown skill")


def record_learning(con, owner, personality, skill, *, day, outcome, evidence_sha256):
    """Record human-admin-reported evidence; digest is a reference, not proof."""
    _identity(personality, skill)
    if type(day) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError("Invalid learning day")
    if date.fromisoformat(day) > datetime.now(timezone.utc).date():
        raise ValueError("Future learning day")
    if type(outcome) is not str or outcome not in ("studied", "assessment_passed", "assessment_failed"):
        raise ValueError("Invalid reported outcome")
    if type(evidence_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", evidence_sha256):
        raise ValueError("Invalid evidence digest")
    if con.in_transaction:
        raise ValueError("Clean transaction required")
    with con:
        con.execute("BEGIN IMMEDIATE")
        _active_admin(con, owner)
        if con.execute("SELECT count(*) FROM master_skill_learning WHERE owner_id=? AND personality=? AND skill_id=?", (owner, personality, skill)).fetchone()[0] >= MAX_RECORDS:
            raise ValueError("Learning history limit reached")
        if con.execute("SELECT 1 FROM master_skill_learning WHERE owner_id=? AND evidence_sha256=?", (owner, evidence_sha256)).fetchone():
            raise ValueError("Evidence already recorded")
        identifier = uuid4().hex
        con.execute("INSERT INTO master_skill_learning(id,owner_id,personality,skill_id,learning_day,outcome,evidence_sha256) VALUES(?,?,?,?,?,?,?)", (identifier, owner, personality, skill, day, outcome, evidence_sha256))
    return identifier


def learning_history(con, owner, personality, skill):
    """Return bounded, distinct personality histories in one read snapshot."""
    _identity(personality, skill)
    owns = not con.in_transaction
    if owns:
        con.execute("BEGIN")
    try:
        _active_admin(con, owner)
        rows = con.execute("SELECT id,learning_day,outcome,evidence_sha256 FROM master_skill_learning WHERE owner_id=? AND personality=? AND skill_id=? ORDER BY learning_day,id LIMIT ?", (owner, personality, skill, MAX_RECORDS + 1)).fetchall()
        if len(rows) > MAX_RECORDS:
            raise ValueError("Learning history limit exceeded")
        records = [dict(zip(("id", "day", "reported_outcome", "evidence_sha256"), row)) for row in rows]
        return {"personality": personality, "skill_id": skill, "records": records,
                "study_days": len({r["day"] for r in records}),
                "reported_passes": sum(r["reported_outcome"] == "assessment_passed" for r in records),
                "reported_failures": sum(r["reported_outcome"] == "assessment_failed" for r in records),
                "evidence_verified": False, "mastery_verified": False,
                "execution_authorized": False}
    finally:
        if owns:
            con.rollback()

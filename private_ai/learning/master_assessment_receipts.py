"""Record assessment-derived digest references, not verified AI authorship."""
import hashlib
import json
from datetime import datetime, timezone

from .master_assessment import assess_answers
from .master_competency import _active_admin, record_learning


def record_submitted_assessment(con, owner, personality, skill, answers):
    """Trusted internal caller supplies authenticated owner; no public endpoint."""
    if con.in_transaction:
        raise ValueError("Clean transaction required")
    _active_admin(con, owner)
    report = assess_answers(personality, skill, answers)
    day = datetime.now(timezone.utc).date().isoformat()
    receipt = {"version": 1, "owner_id": owner, "learning_day": day,
               "report_sha256": report["report_sha256"]}
    digest = hashlib.sha256(json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    outcome = "assessment_passed" if report["assessment_passed"] else "assessment_failed"
    identifier = record_learning(con, owner, personality, skill, day=day,
                                 outcome=outcome, evidence_sha256=digest)
    return {"learning_record_id": identifier, "receipt": receipt,
            "receipt_sha256": digest, "report": report,
            "full_report_persisted": False, "execution_authorized": False}

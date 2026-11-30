"""Persist measured declarative tests without granting approval or installation."""
import json
from uuid import uuid4
from private_ai.knowledge.research_store import _canonical,_digest
from private_ai.knowledge.reviewed_research import evidence_snapshot,_begin
from private_ai.research.job_queue import active_admin
from private_ai.research.read_snapshot import read_snapshot
from .skill_proposals import get_proposal
from .skill_test_runner import validate_artifact,run_tests
from .skill_report_verification import verify_report

def _current(con,owner,pid,digest):
    if not active_admin(con,owner):
        raise PermissionError("Administrator required")
    proposal=get_proposal(con,owner,pid)
    if not proposal or proposal["sha256"]!=digest or proposal["status"]!="draft":
        raise ValueError("Unavailable or stale proposal")
    spec=proposal["spec"]
    snap=evidence_snapshot(con,owner,spec["draft_id"])
    if (snap is None or snap["draft"]["status"]!="awaiting_review"
            or snap["draft"]["report"]["report_sha256"]!=spec["report_sha256"]):
        raise ValueError("Unavailable research evidence")
    return proposal

def create_test_run(con,owner,pid,proposal_sha256,artifact):
    artifact=validate_artifact(artifact)
    encoded=_canonical(artifact)
    if len(encoded)>20000:
        raise ValueError("Artifact too large")
    with read_snapshot(con):
        _current(con,owner,pid,proposal_sha256)
    report=run_tests(artifact)
    artifact_sha256=_digest(encoded)
    report.update(proposal_id=pid,proposal_sha256=proposal_sha256,
                  artifact_sha256=artifact_sha256)
    payload=_canonical(report)
    rid=uuid4().hex
    with con:
        _begin(con)
        _current(con,owner,pid,proposal_sha256)
        con.execute("INSERT INTO research_skill_test_runs(id,owner_id,proposal_id,proposal_sha256,artifact_json,artifact_sha256,report_json,report_sha256,status) VALUES(?,?,?,?,?,?,?,?,?)",
                    (rid,owner,pid,proposal_sha256,encoded,artifact_sha256,payload,_digest(payload),report["status"]))
    return rid

def get_test_run(con,owner,rid):
    row=con.execute("SELECT proposal_id,proposal_sha256,artifact_json,artifact_sha256,report_json,report_sha256,status,created_at FROM research_skill_test_runs WHERE owner_id=? AND id=?",(owner,rid)).fetchone()
    if row is None:
        return None
    pid,pdigest,artifact,adigest,raw,digest,status,created=row
    if _digest(artifact)!=adigest or _digest(raw)!=digest:
        raise ValueError("Test run integrity failure")
    report=json.loads(raw)
    if (not isinstance(report,dict) or report.get("proposal_id")!=pid
            or report.get("proposal_sha256")!=pdigest or report.get("artifact_sha256")!=adigest
            or report.get("status")!=status or report.get("installation_allowed") is not False):
        raise ValueError("Test run binding mismatch")
    verify_report(validate_artifact(json.loads(artifact)),report)
    return {"id":rid,"report":report,"report_sha256":digest,"created_at":created}

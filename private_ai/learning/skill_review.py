"""Approval for restricted declarative artifacts only; does not install or execute."""
from private_ai.knowledge.reviewed_research import _begin
from private_ai.research.job_queue import active_admin
from private_ai.research.read_snapshot import read_snapshot
from .skill_test_store import _current,get_test_run

DECISIONS=("approved","rejected","changes_requested","revoked")

def _latest_proposal(con,owner,pid,digest):
    proposal=_current(con,owner,pid,digest)
    latest=con.execute("SELECT id FROM research_skill_proposals WHERE owner_id=? AND skill_name=? ORDER BY version DESC LIMIT 1",
                       (owner,proposal["spec"]["skill_name"])).fetchone()
    if latest is None or latest[0]!=pid:
        raise ValueError("Superseded proposal")
    return proposal

def _tested(con,owner,pid,digest,rid,report_digest,artifact_digest):
    test=get_test_run(con,owner,rid)
    if not test or test["report_sha256"]!=report_digest:
        raise ValueError("Unavailable or stale test report")
    report=test["report"]
    if (report.get("proposal_id")!=pid or report.get("proposal_sha256")!=digest
            or report.get("artifact_sha256")!=artifact_digest
            or report.get("status")!="passed" or report.get("runner")!="bounded_text_v1"
            or report.get("arbitrary_code_executed") is not False
            or report.get("installation_allowed") is not False):
        raise ValueError("Test does not qualify for review")
    for key in ("functional_cases","boundary_checks"):
        cases=report.get(key)
        if not isinstance(cases,list) or not cases or not all(isinstance(c,dict) and c.get("passed") is True for c in cases):
            raise ValueError("Incomplete or failed tests")
    return test

def review(con,owner,pid,proposal_sha256,decision,note,*,test_run_id=None,
           test_report_sha256=None,artifact_sha256=None,acknowledge_scope=False):
    if decision not in DECISIONS or not isinstance(note,str) or not 1<=len(note.strip())<=2000:
        raise ValueError("Invalid decision or review note")
    with con:
        _begin(con)
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        if decision=="revoked":
            # Permit revocation even if supporting evidence is damaged or superseded.
            row=con.execute("SELECT spec_sha256 FROM research_skill_proposals WHERE owner_id=? AND id=?",(owner,pid)).fetchone()
            if not row or row[0]!=proposal_sha256:
                raise ValueError("Unavailable proposal")
        else:
            _latest_proposal(con,owner,pid,proposal_sha256)
        if decision=="approved":
            if acknowledge_scope is not True:
                raise ValueError("Acknowledge restricted test coverage")
            _tested(con,owner,pid,proposal_sha256,test_run_id,test_report_sha256,artifact_sha256)
        elif any(v is not None for v in (test_run_id,test_report_sha256,artifact_sha256)):
            raise ValueError("Test binding only for approvals")
        cur=con.execute("INSERT INTO research_skill_reviews(owner_id,proposal_id,proposal_sha256,test_run_id,test_report_sha256,artifact_sha256,decision,review_note) VALUES(?,?,?,?,?,?,?,?)",
                        (owner,pid,proposal_sha256,test_run_id,test_report_sha256,artifact_sha256,decision,note.strip()))
        con.execute("UPDATE research_skill_installations SET enabled=0 WHERE owner_id=? AND proposal_id=?",(owner,pid))
        return cur.lastrowid

def history(con,owner,pid):
    """Read owner-scoped decisions from one snapshot."""
    with read_snapshot(con):
        return _history(con,owner,pid)


def _history(con,owner,pid):
    if not active_admin(con,owner):
        raise PermissionError("Administrator required")
    keys=("id","proposal_sha256","test_run_id","test_report_sha256","artifact_sha256","decision","review_note","created_at")
    return [dict(zip(keys,row)) for row in con.execute("SELECT "+",".join(keys)+" FROM research_skill_reviews WHERE owner_id=? AND proposal_id=? ORDER BY id DESC LIMIT 100",(owner,pid))]

def current_approval(con,owner,pid):
    """Check current approval and all bindings in one snapshot."""
    with read_snapshot(con):
        return _current_approval(con,owner,pid)


def _current_approval(con,owner,pid):
    """Never trust a stored approval without rechecking its exact bindings."""
    if not active_admin(con,owner):
        raise PermissionError("Administrator required")
    row=con.execute("SELECT id,proposal_sha256,test_run_id,test_report_sha256,artifact_sha256,decision FROM research_skill_reviews WHERE owner_id=? AND proposal_id=? ORDER BY id DESC LIMIT 1",(owner,pid)).fetchone()
    if not row or row[5]!="approved":
        return None
    rid,digest,test_id,test_digest,artifact_digest,_=row
    try:
        _latest_proposal(con,owner,pid,digest)
        _tested(con,owner,pid,digest,test_id,test_digest,artifact_digest)
    except (ValueError,TypeError,KeyError):
        return None
    return {"review_id":rid,"proposal_id":pid,"proposal_sha256":digest,
            "test_run_id":test_id,"test_report_sha256":test_digest,
            "artifact_sha256":artifact_digest,"scope":"bounded_text_v1",
            "general_skill_requirements_verified":False,"installed":False}

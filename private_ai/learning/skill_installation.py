"""Registry for bounded text skills only; never installs packages or executes generated code."""
import json
from uuid import uuid4
from private_ai.knowledge.reviewed_research import _begin
from private_ai.knowledge.research_store import _digest
from private_ai.research.job_queue import active_admin
from private_ai.research.read_snapshot import read_snapshot
from .skill_review import current_approval
from .skill_proposals import get_proposal
from .skill_test_runner import run_tests,MAX_INPUT
from .skill_capabilities import authorize_artifact_scope,check_artifact_restrictions
from .skill_process import execute_isolated
from .skill_policies import load_policy,ensure_policy_locked

class SkillPaused(PermissionError):
    pass

def _artifact(con,owner,pid,review_id,digest,skill_name=None):
    approval=current_approval(con,owner,pid)
    if not approval or approval["review_id"]!=review_id or approval["artifact_sha256"]!=digest:
        raise ValueError("Current exact approval required")
    proposal=get_proposal(con,owner,pid)
    if not proposal or (skill_name is not None and proposal["spec"]["skill_name"]!=skill_name):
        raise ValueError("Installation skill name mismatch")
    row=con.execute("SELECT artifact_json FROM research_skill_test_runs WHERE owner_id=? AND id=?",
                    (owner,approval["test_run_id"])).fetchone()
    if not row or _digest(row[0])!=digest:
        raise ValueError("Artifact integrity failure")
    return authorize_artifact_scope(approval,json.loads(row[0]))

def _require_unpaused(con):
    control=con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()
    if not control or control[0]!=0:
        raise SkillPaused("Private AI paused or unavailable")


def install_skill(con,owner,pid,review_id):
    with con:
        _begin(con)
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        _require_unpaused(con)
        if type(review_id) is not int or review_id<=0:
            raise ValueError("Invalid review identifier")
        approval=current_approval(con,owner,pid)
        if not approval or approval["review_id"]!=review_id:
            raise ValueError("Current approval required")
        digest=approval["artifact_sha256"]
        artifact=_artifact(con,owner,pid,review_id,digest)
        if run_tests(artifact)["status"]!="passed":
            raise ValueError("Installation retest failed")
        proposal=get_proposal(con,owner,pid)
        existing=con.execute("SELECT id,proposal_id,skill_name,artifact_sha256 FROM research_skill_installations WHERE owner_id=? AND review_id=?",(owner,review_id)).fetchone()
        if existing:
            if tuple(existing[1:])!=(pid,proposal["spec"]["skill_name"],digest):
                raise ValueError("Existing installation binding mismatch")
            check_artifact_restrictions(artifact,load_policy(con,owner,proposal["spec"]["skill_name"])["policy"])
            return existing[0]
        policy=ensure_policy_locked(con,owner,proposal["spec"]["skill_name"])
        check_artifact_restrictions(artifact,policy["policy"])
        iid=uuid4().hex
        con.execute("INSERT INTO research_skill_installations(id,owner_id,proposal_id,review_id,skill_name,artifact_sha256) VALUES(?,?,?,?,?,?)",
                    (iid,owner,pid,review_id,proposal["spec"]["skill_name"],digest))
        return iid

def set_enabled(con,owner,iid,enabled):
    if type(enabled) is not bool:
        raise ValueError("Boolean required")
    with con:
        _begin(con)
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        row=con.execute("SELECT proposal_id,review_id,artifact_sha256,skill_name FROM research_skill_installations WHERE owner_id=? AND id=?",(owner,iid)).fetchone()
        if not row:
            raise ValueError("Installation unavailable")
        if enabled:
            _require_unpaused(con)
            artifact=_artifact(con,owner,*row)
            check_artifact_restrictions(artifact,load_policy(con,owner,row[3])["policy"])
            con.execute("UPDATE research_skill_installations SET enabled=0 WHERE owner_id=? AND skill_name=?",(owner,row[3]))
        con.execute("UPDATE research_skill_installations SET enabled=? WHERE owner_id=? AND id=?",(int(enabled),owner,iid))

def inventory(con,owner):
    """Read registry and effective approval state in one snapshot."""
    with read_snapshot(con):
        return _inventory(con,owner)


def _inventory(con,owner):
    if not active_admin(con,owner):
        raise PermissionError("Administrator required")
    rows=con.execute("SELECT id,proposal_id,review_id,skill_name,enabled,artifact_sha256 FROM research_skill_installations WHERE owner_id=? ORDER BY created_at DESC,id DESC LIMIT 100",(owner,)).fetchall()
    result=[]
    for iid,pid,rid,name,enabled,digest in rows:
        effective=bool(enabled)
        if effective:
            try:
                artifact=_artifact(con,owner,pid,rid,digest,name)
                check_artifact_restrictions(artifact,load_policy(con,owner,name)["policy"])
            except (ValueError,TypeError,KeyError):
                effective=False
        result.append(dict(id=iid,proposal_id=pid,review_id=rid,skill_name=name,enabled=int(effective)))
    return result

def execute_skill(con,owner,iid,value):
    if not isinstance(value,str) or len(value)>MAX_INPUT:
        raise ValueError("Input limit exceeded")
    with con:
        _begin(con)
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        _require_unpaused(con)
        row=con.execute("SELECT proposal_id,review_id,artifact_sha256,skill_name FROM research_skill_installations WHERE owner_id=? AND id=? AND enabled=1",(owner,iid)).fetchone()
        if not row:
            raise ValueError("Enabled skill unavailable")
        artifact=_artifact(con,owner,*row)
        return execute_isolated(artifact,value,load_policy(con,owner,row[3])["policy"])

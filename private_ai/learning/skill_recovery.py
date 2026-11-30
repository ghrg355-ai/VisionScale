"""Rollback creates a new proposal, never resurrects a previous approval."""
import json
from uuid import uuid4
from private_ai.knowledge.reviewed_research import _begin,evidence_snapshot
from private_ai.knowledge.research_store import _canonical,_digest
from private_ai.research.job_queue import active_admin
from private_ai.research.read_snapshot import read_snapshot
from .skill_proposals import get_proposal

def prepare_rollback(con,owner,pid,expected_sha256,expected_latest,note):
    if not isinstance(note,str) or not 1<=len(note.strip())<=1000:
        raise ValueError("Rollback reason required")
    with con:
        _begin(con)
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        old=get_proposal(con,owner,pid)
        if not old or old["sha256"]!=expected_sha256 or old["status"]!="draft":
            raise ValueError("Historical proposal unavailable")
        spec=old["spec"]
        latest=con.execute("SELECT id,version FROM research_skill_proposals WHERE owner_id=? AND skill_name=? ORDER BY version DESC LIMIT 1",(owner,spec["skill_name"])).fetchone()
        if not latest or latest[0]!=expected_latest or latest[0]==pid:
            raise ValueError("Stale rollback target")
        snap=evidence_snapshot(con,owner,spec["draft_id"])
        if not snap or snap["draft"]["status"]!="awaiting_review" or snap["draft"]["report"]["report_sha256"]!=spec["report_sha256"]:
            raise ValueError("Historical evidence unavailable")
        new_id=uuid4().hex
        spec=dict(spec,rollback={"source_proposal_id":pid,"source_sha256":expected_sha256,"reason":note.strip(),"new_proposal_id":new_id})
        payload=_canonical(spec)
        if len(payload)>100000:
            raise ValueError("Proposal too large")
        con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version,parent_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (new_id,owner,spec["skill_name"],spec["objective"],spec["draft_id"],spec["report_sha256"],payload,_digest(payload),latest[1]+1,latest[0]))
        con.execute("UPDATE research_skill_installations SET enabled=0 WHERE owner_id=? AND skill_name=?",(owner,spec["skill_name"]))
        return new_id

def verify_skill_history(con):
    """Check persisted digests and relationships, including obsolete decisions."""
    with read_snapshot(con):
        return _verify_skill_history(con)


def _verify_skill_history(con):
    from .skill_test_store import get_test_run
    from .skill_policies import verify_policies
    verify_policies(con)
    tables={r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    stages=("research_skill_proposals","research_skill_test_runs","research_skill_reviews","research_skill_installations")
    present=[name for name in stages if name in tables]
    if present!=list(stages[:len(present)]):
        raise ValueError("Incomplete skill history schema")
    if not present:
        return
    for pid,owner,name,did,digest,parent,version in con.execute("SELECT id,owner_id,skill_name,draft_id,report_sha256,parent_id,version FROM research_skill_proposals"):
        p=get_proposal(con,owner,pid)
        spec=p["spec"]
        if (spec["skill_name"],spec["draft_id"],spec["report_sha256"])!=(name,did,digest):
            raise ValueError("Proposal metadata mismatch")
        snapshot=evidence_snapshot(con,owner,did)
        if not snapshot or snapshot["draft"]["report"]["report_sha256"]!=digest:
            raise ValueError("Proposal source mismatch")
        if parent is None:
            if version!=1:
                raise ValueError("Missing parent")
        else:
            prev=con.execute("SELECT owner_id,skill_name,version FROM research_skill_proposals WHERE id=?",(parent,)).fetchone()
            if not prev or tuple(prev)!=(owner,name,version-1):
                raise ValueError("Parent binding mismatch")
        if "rollback" in spec:
            rollback=spec["rollback"]
            if (not isinstance(rollback,dict) or set(rollback)!={"source_proposal_id","source_sha256","reason","new_proposal_id"}
                    or rollback["new_proposal_id"]!=pid or not isinstance(rollback["reason"],str)
                    or not 1<=len(rollback["reason"].strip())<=1000):
                raise ValueError("Rollback metadata mismatch")
            old=get_proposal(con,owner,rollback["source_proposal_id"])
            if (not old or old["version"]>=version or old["sha256"]!=rollback["source_sha256"]
                    or {k:v for k,v in old["spec"].items() if k!="rollback"}!={k:v for k,v in spec.items() if k!="rollback"}):
                raise ValueError("Rollback provenance mismatch")
    if "research_skill_test_runs" not in tables:
        return
    for rid,owner,pid,digest in con.execute("SELECT id,owner_id,proposal_id,proposal_sha256 FROM research_skill_test_runs"):
        get_test_run(con,owner,rid)
        p=get_proposal(con,owner,pid)
        if not p or p["sha256"]!=digest:
            raise ValueError("Test proposal mismatch")
    if "research_skill_reviews" not in tables:
        return
    for owner,pid,digest,rid,rd,ad,decision in con.execute("SELECT owner_id,proposal_id,proposal_sha256,test_run_id,test_report_sha256,artifact_sha256,decision FROM research_skill_reviews"):
        p=get_proposal(con,owner,pid)
        if not p or p["sha256"]!=digest:
            raise ValueError("Review proposal mismatch")
        if decision=="approved":
            t=get_test_run(con,owner,rid)
            if not t or t["report_sha256"]!=rd or t["report"]["artifact_sha256"]!=ad or t["report"]["proposal_id"]!=pid or t["report"]["proposal_sha256"]!=digest or t["report"]["status"]!="passed":
                raise ValueError("Review test mismatch")
    if "research_skill_installations" not in tables:
        return
    for owner,pid,rid,name,digest in con.execute("SELECT owner_id,proposal_id,review_id,skill_name,artifact_sha256 FROM research_skill_installations"):
        p=get_proposal(con,owner,pid)
        r=con.execute("SELECT owner_id,proposal_id,artifact_sha256,decision FROM research_skill_reviews WHERE id=?",(rid,)).fetchone()
        if not p or p["spec"]["skill_name"]!=name or not r or tuple(r)!=(owner,pid,digest,"approved"):
            raise ValueError("Installation binding mismatch")

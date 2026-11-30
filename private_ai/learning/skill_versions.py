"""Historical versions remain inspectable; superseded approvals cannot authorize execution."""
from private_ai.research.job_queue import active_admin
from private_ai.research.read_snapshot import read_snapshot
from .skill_proposals import get_proposal
from .skill_review import current_approval

def versions(con,owner,name):
    """Read historical versions and approval states consistently."""
    with read_snapshot(con):
        return _versions(con,owner,name)


def _versions(con,owner,name):
    if not active_admin(con,owner):
        raise PermissionError("Administrator required")
    if not isinstance(name,str) or not 1<=len(name)<=80:
        raise ValueError("Invalid skill name")
    rows=con.execute("SELECT id FROM research_skill_proposals WHERE owner_id=? AND skill_name=? ORDER BY version DESC LIMIT 100",(owner,name)).fetchall()
    result=[]
    for (pid,) in rows:
        p=get_proposal(con,owner,pid)
        result.append({"id":pid,"version":p["version"],"parent_id":p["parent_id"],
                       "sha256":p["sha256"],"status":p["status"],
                       "current_approval":current_approval(con,owner,pid)})
    return result

def compare_versions(con,owner,left,right):
    """Compare both owner-scoped versions in one snapshot."""
    with read_snapshot(con):
        return _compare_versions(con,owner,left,right)


def _compare_versions(con,owner,left,right):
    if not active_admin(con,owner):
        raise PermissionError("Administrator required")
    a,b=get_proposal(con,owner,left),get_proposal(con,owner,right)
    if not a or not b or a["spec"]["skill_name"]!=b["spec"]["skill_name"]:
        raise ValueError("Comparable versions unavailable")
    fields=("objective","design","citations","draft_id","report_sha256")
    return {"skill_name":a["spec"]["skill_name"],"from_version":a["version"],
            "to_version":b["version"],"changed_fields":[k for k in fields if a["spec"][k]!=b["spec"][k]],
            "from_sha256":a["sha256"],"to_sha256":b["sha256"],
            "compatibility_verified":False,"rollback_authorized":False}

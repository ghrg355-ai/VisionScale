"""Bounded, owner-scoped research task history."""
from .job_queue import active_admin
from .read_snapshot import read_snapshot

STATUSES = ("queued", "running", "completed", "failed")
FIELDS = ("id","command","topic","status","draft_id","schedule_id","created_at","updated_at")

def list_jobs(con,owner,*,status=None,limit=25):
    if status is not None and status not in STATUSES:
        raise ValueError("Invalid job status")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Invalid job limit")
    with read_snapshot(con):
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        sql="SELECT "+",".join(FIELDS)+" FROM private_research_jobs WHERE owner_id=?"
        args=[owner]
        if status is not None:
            sql+=" AND status=?"
            args.append(status)
        sql+=" ORDER BY created_at DESC,id DESC LIMIT ?"
        args.append(limit)
        return [dict(zip(FIELDS,row)) for row in con.execute(sql,args)]

"""Read-only, owner-scoped research dashboard summary."""
from .job_queue import active_admin

def research_overview(con,owner):
    if not active_admin(con,owner):
        raise PermissionError("Administrator required")
    jobs={status:0 for status in ("queued","running","completed","failed")}
    schedules={status:0 for status in ("active","paused","cancelled")}
    for status,count in con.execute("SELECT status,count(*) FROM private_research_jobs WHERE owner_id=? GROUP BY status",(owner,)):
        if status in jobs:
            jobs[status]=count
    for status,count in con.execute("SELECT status,count(*) FROM private_research_schedules WHERE owner_id=? GROUP BY status",(owner,)):
        if status in schedules:
            schedules[status]=count
    return {"jobs":jobs,"schedules":schedules}

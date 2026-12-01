"""Durable scheduler. UTC fixed intervals; supervised external ticks required."""
import time
from uuid import uuid4
from .job_queue import active_admin,research_allowed,_expire_locked
from security.research_manifest import schedule_matches, renew_schedule

INTERVALS={"daily":86400,"weekly":604800,"monthly":2592000,"continuous":900}

def _now(now):
    if now is None:
        return int(time.time())
    if type(now) is not int or not 0<=now<=4102444800:
        raise ValueError("Invalid scheduler time")
    return now

def create_schedule(con,owner,command,topic,cadence,interval_seconds=None,*,now=None):
    if command not in ("research","skill-research") or not isinstance(topic,str) or not 1<=len(topic.strip())<=4000:
        raise ValueError("Invalid schedule topic")
    if cadence=="custom":
        interval=interval_seconds
    elif cadence in INTERVALS:
        if interval_seconds is not None:
            raise ValueError("Unexpected custom interval")
        interval=INTERVALS[cadence]
    else:
        raise ValueError("Invalid cadence")
    if type(interval) is not int or not 900<=interval<=31536000:
        raise ValueError("Interval outside 15 minute to 365 day bounds")
    with con:
        con.execute("BEGIN IMMEDIATE")
        if not research_allowed(con,owner):
            raise PermissionError("Research unavailable")
        if con.execute("SELECT count(*) FROM private_research_schedules WHERE owner_id=? AND status!='cancelled'",(owner,)).fetchone()[0]>=20:
            raise ValueError("Schedule limit reached")
        sid=uuid4().hex
        con.execute("INSERT INTO private_research_schedules(id,owner_id,command,topic,cadence,interval_seconds,next_run) VALUES(?,?,?,?,?,?,?)",
                    (sid,owner,command,topic.strip(),cadence,interval,_now(now)+interval))
        return sid

def list_schedules(con,owner):
    return [dict(zip(("id","command","topic","cadence","interval_seconds","status","next_run","last_run"),row))
            for row in con.execute("SELECT id,command,topic,cadence,interval_seconds,status,next_run,last_run FROM private_research_schedules WHERE owner_id=? ORDER BY created_at DESC,id DESC LIMIT 100",(owner,))]

def change_status(con,owner,sid,action,*,now=None):
    if action not in ("pause","resume","cancel"):
        raise ValueError("Invalid action")
    with con:
        con.execute("BEGIN IMMEDIATE")
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        row=con.execute("SELECT status,interval_seconds FROM private_research_schedules WHERE owner_id=? AND id=?",(owner,sid)).fetchone()
        if row is None:
            return False
        status,interval=row
        if status=="cancelled":
            raise ValueError("Cancelled schedules cannot be resumed")
        if action=="resume":
            if not research_allowed(con,owner):
                raise PermissionError("Research unavailable")
            if status!="paused":
                raise ValueError("Only paused schedules can resume")
            renew_schedule(con,sid)
            con.execute("UPDATE private_research_schedules SET status='active',next_run=? WHERE id=?",(_now(now)+interval,sid))
        else:
            con.execute("UPDATE private_research_schedules SET status=? WHERE id=?",("paused" if action=="pause" else "cancelled",sid))
            con.execute("UPDATE private_research_jobs SET status='failed',updated_at=CURRENT_TIMESTAMP WHERE schedule_id=? AND owner_id=? AND status IN ('queued','running')",(sid,owner))
        return True

def tick(con,*,now=None,limit=5):
    now=_now(now)
    if type(limit) is not int or not 1<=limit<=5:
        raise ValueError("Invalid scheduler batch limit")
    jobs=[]
    with con:
        con.execute("BEGIN IMMEDIATE")
        _expire_locked(con)
        rows=con.execute("SELECT id,owner_id,command,topic,interval_seconds FROM private_research_schedules WHERE status='active' AND next_run<=? ORDER BY next_run,id LIMIT 100",(now,)).fetchall()
        for sid,owner,command,topic,interval in rows:
            if not research_allowed(con,owner) or not schedule_matches(con,sid):
                con.execute("UPDATE private_research_schedules SET status='paused' WHERE id=?",(sid,))
                con.execute("UPDATE private_research_jobs SET status='failed',updated_at=CURRENT_TIMESTAMP WHERE schedule_id=? AND owner_id=? AND status IN ('queued','running')",(sid,owner))
                continue
            if len(jobs)>=limit:
                break
            if con.execute("SELECT 1 FROM private_research_jobs WHERE schedule_id=? AND status IN ('queued','running')",(sid,)).fetchone():
                continue
            if con.execute("SELECT count(*) FROM private_research_jobs WHERE owner_id=? AND status IN ('queued','running')",(owner,)).fetchone()[0]>=5:
                continue
            jid=uuid4().hex
            con.execute("INSERT INTO private_research_jobs(id,owner_id,command,topic,schedule_id) VALUES(?,?,?,?,?)",(jid,owner,command,topic,sid))
            con.execute("UPDATE private_research_schedules SET last_run=?,next_run=? WHERE id=?",(now,now+interval,sid))
            jobs.append(jid)
    return jobs

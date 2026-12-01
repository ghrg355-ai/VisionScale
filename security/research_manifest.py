"""Exact, revision-bound research task scope. No delegated network grant."""
from security.approval_binding import revision


def schema(con):
    con.execute("""CREATE TABLE IF NOT EXISTS research_task_manifests (
        job_id TEXT PRIMARY KEY REFERENCES private_research_jobs(id) ON DELETE CASCADE,
        owner_id TEXT NOT NULL, command TEXT NOT NULL, topic TEXT NOT NULL,
        schedule_id TEXT, revision INTEGER NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS research_schedule_manifests (
        schedule_id TEXT PRIMARY KEY REFERENCES private_research_schedules(id) ON DELETE CASCADE,
        owner_id TEXT NOT NULL, command TEXT NOT NULL, topic TEXT NOT NULL,
        cadence TEXT NOT NULL, interval_seconds INTEGER NOT NULL, revision INTEGER NOT NULL)""")
    con.execute("""CREATE TRIGGER IF NOT EXISTS p02_bind_research_task AFTER INSERT ON private_research_jobs
        BEGIN INSERT INTO research_task_manifests
        SELECT NEW.id,NEW.owner_id,NEW.command,NEW.topic,NEW.schedule_id,revision
        FROM ai_permission_revision WHERE id=1; END""")
    con.execute("""CREATE TRIGGER IF NOT EXISTS p02_bind_research_schedule AFTER INSERT ON private_research_schedules
        BEGIN INSERT INTO research_schedule_manifests
        SELECT NEW.id,NEW.owner_id,NEW.command,NEW.topic,NEW.cadence,NEW.interval_seconds,revision
        FROM ai_permission_revision WHERE id=1; END""")
    # Fail closed for pre-upgrade active work; no automatic binding of legacy rows.
    con.execute("""UPDATE private_research_jobs SET status='failed',updated_at=CURRENT_TIMESTAMP
        WHERE status IN ('queued','running') AND NOT EXISTS
        (SELECT 1 FROM research_task_manifests m WHERE m.job_id=private_research_jobs.id)""")
    con.execute("""UPDATE private_research_schedules SET status='paused' WHERE status='active'
        AND NOT EXISTS (SELECT 1 FROM research_schedule_manifests m WHERE m.schedule_id=private_research_schedules.id)""")


def current_job(con, jid):
    return bool(con.execute("""SELECT 1 FROM private_research_jobs j
        JOIN research_task_manifests m ON m.job_id=j.id
        JOIN ai_permission_revision v ON v.id=1 AND v.revision=m.revision
        WHERE j.id=? AND j.owner_id=m.owner_id AND j.command=m.command
        AND j.topic=m.topic AND j.schedule_id IS m.schedule_id""", (jid,)).fetchone())


def schedule_matches(con, sid, *, current=True):
    sql = """SELECT 1 FROM private_research_schedules s
        JOIN research_schedule_manifests m ON m.schedule_id=s.id
        WHERE s.id=? AND s.owner_id=m.owner_id AND s.command=m.command
        AND s.topic=m.topic AND s.cadence=m.cadence AND s.interval_seconds=m.interval_seconds"""
    if current:
        sql += " AND EXISTS (SELECT 1 FROM ai_permission_revision v WHERE v.id=1 AND v.revision=m.revision)"
    return bool(con.execute(sql, (sid,)).fetchone())


def renew_schedule(con, sid):
    """Rebind only unchanged scope after explicit human resumption in a write transaction."""
    rev=revision(con)
    if not con.in_transaction or rev is None or not schedule_matches(con,sid,current=False):
        raise ValueError("Schedule scope unavailable; create a fresh schedule")
    con.execute("UPDATE research_schedule_manifests SET revision=? WHERE schedule_id=?", (rev,sid))

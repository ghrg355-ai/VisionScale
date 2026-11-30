"""Shared fail-closed worker admission predicate; callers own transactions."""

_ELIGIBLE = """EXISTS (
    SELECT 1 FROM auth_accounts a JOIN main_admin_identity m ON m.account_id=a.id
    WHERE a.id=messaging_jobs.account_id AND m.id=1 AND a.role='admin' AND a.disabled=0
) AND EXISTS (
    SELECT 1 FROM conversations c JOIN conversation_metadata m ON m.conversation_id=c.id
    WHERE c.id=messaging_jobs.conversation_id AND c.archived=0 AND m.deleted_at IS NULL
    AND m.owner_account_id=messaging_jobs.account_id
) AND EXISTS (SELECT 1 FROM ai_control WHERE id=1 AND paused=0)"""


def next_job(con):
    return con.execute("SELECT account_id,id FROM messaging_jobs WHERE status='queued' AND attempts<3 AND "
                       + _ELIGIBLE + " ORDER BY created_at,id LIMIT 1").fetchone()


def claim(con, account, job):
    return con.execute("UPDATE messaging_jobs SET status='processing',attempts=attempts+1,updated_at=CURRENT_TIMESTAMP "
                       "WHERE id=? AND account_id=? AND status='queued' AND attempts<3 AND "
                       + _ELIGIBLE, (job, account)).rowcount


def processing_allowed(con, account, job):
    return con.execute("SELECT 1 FROM messaging_jobs WHERE id=? AND account_id=? AND status='processing' AND "
                       + _ELIGIBLE, (job, account)).fetchone() is not None

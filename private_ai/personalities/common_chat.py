"""Shared conversation identity bindings; legacy records remain unlabelled."""
from private_ai.personalities.registry import resolve
from security.capability_gateway import operation_allowed

def schema(con):
    for table in ("messaging_jobs","communications"):
        if "personality" not in {r[1] for r in con.execute("PRAGMA table_info("+table+")")}:
            con.execute("ALTER TABLE "+table+" ADD COLUMN personality TEXT CHECK(personality IN ('male','female'))")

    # Bind the chosen personality at enqueue; neither retry nor processing may retarget it.
    con.execute("""CREATE TRIGGER IF NOT EXISTS p03_fixed_job_personality
        BEFORE UPDATE OF personality ON messaging_jobs
        WHEN OLD.personality IS NOT NEW.personality
        BEGIN SELECT RAISE(ABORT,'Messaging personality is immutable'); END""")

def active(con,account):
    return operation_allowed(con,account,"conversation","conversation_assistance")

def target(con,account,job):
    row=con.execute("SELECT personality FROM messaging_jobs WHERE account_id=? AND id=?",(account,job)).fetchone()
    if row is None: raise ValueError("Unknown job")
    return resolve(row[0]).id if row[0] is not None else None

def scoped_notes(con,account,personality):
    resolve(personality)
    return con.execute("SELECT scope,body FROM personality_notes WHERE account=? AND scope IN (?, 'shared') ORDER BY id DESC LIMIT 12",(account,personality)).fetchall()

def cancel_active(con,account):
    """Cancel only this owner's labelled queued/processing jobs in caller's write transaction."""
    if not con.in_transaction:
        raise ValueError("Cancellation requires a transaction")
    from security.private_scope import is_main_admin
    if not is_main_admin(con,account):
        return 0
    return con.execute("UPDATE messaging_jobs SET status='cancelled',response=NULL,updated_at=CURRENT_TIMESTAMP WHERE account_id=? AND personality IN ('male','female') AND status IN ('queued','processing')",(account,)).rowcount

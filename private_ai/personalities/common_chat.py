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

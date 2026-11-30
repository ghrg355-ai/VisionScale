"""Shared conversation identity bindings; legacy records remain unlabelled."""
from private_ai.personalities.registry import resolve
from security.private_scope import is_main_admin

def schema(con):
    for table in ("messaging_jobs","communications"):
        if "personality" not in {r[1] for r in con.execute("PRAGMA table_info("+table+")")}:
            con.execute("ALTER TABLE "+table+" ADD COLUMN personality TEXT CHECK(personality IN ('male','female'))")

def active(con,account):
    return is_main_admin(con,account) and bool(con.execute(
        "SELECT 1 FROM ai_control c JOIN ai_admin_identity a ON a.id=1 "
        "JOIN ai_admin_permissions p ON p.capability='conversation_assistance' AND p.enabled=1 "
        "WHERE c.id=1 AND c.paused=0 AND a.enabled=1").fetchone())

def target(con,account,job):
    row=con.execute("SELECT personality FROM messaging_jobs WHERE account_id=? AND id=?",(account,job)).fetchone()
    if row is None: raise ValueError("Unknown job")
    return resolve(row[0]).id if row[0] is not None else None

def scoped_notes(con,account,personality):
    resolve(personality)
    return con.execute("SELECT scope,body FROM personality_notes WHERE account=? AND scope IN (?, 'shared') ORDER BY id DESC LIMIT 12",(account,personality)).fetchall()

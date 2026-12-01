"""Revision-bound hierarchy approvals; callers own the write transaction."""
import hashlib
import json


def schema(con):
    existed = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_permission_revision'").fetchone()
    con.execute("CREATE TABLE IF NOT EXISTS ai_permission_revision(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL CHECK(revision>=0))")
    if not existed:
        con.execute("INSERT INTO ai_permission_revision VALUES(1,0)")
    con.execute("CREATE TABLE IF NOT EXISTS ai_approval_bindings(approval_id INTEGER PRIMARY KEY REFERENCES ai_admin_approvals(id), revision INTEGER NOT NULL, digest TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS ai_approval_decisions(approval_id INTEGER PRIMARY KEY REFERENCES ai_approval_bindings(approval_id), reviewer INTEGER NOT NULL, revision INTEGER NOT NULL, digest TEXT NOT NULL)")
    for table in ('ai_admin_identity', 'ai_admin_permissions'):
        for event in ('INSERT', 'DELETE', 'UPDATE'):
            condition = ' WHEN OLD.enabled IS NOT NEW.enabled' if event == 'UPDATE' else ''
            if event == 'UPDATE' and table == 'ai_admin_permissions':
                condition += ' OR OLD.capability IS NOT NEW.capability'
            con.execute(f"CREATE TRIGGER IF NOT EXISTS p02_revision_{table}_{event.lower()} AFTER {event} ON {table}{condition} BEGIN UPDATE ai_permission_revision SET revision=revision+1 WHERE id=1; END")


def revision(con):
    row = con.execute("SELECT revision FROM ai_permission_revision WHERE id=1").fetchone()
    return row[0] if row and type(row[0]) is int and row[0]>=0 else None


def _digest(con, aid, rev):
    row = con.execute("SELECT capability,instruction,requested_by FROM ai_admin_approvals WHERE id=?", (aid,)).fetchone()
    if not row:
        return None
    link = con.execute("SELECT request_id FROM ai_conversation_proposals WHERE approval_id=?", (aid,)).fetchone()
    payload = [1, aid, rev, *row, link[0] if link else None]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()


def bind_proposal(con, aid):
    rev = revision(con)
    digest = _digest(con, aid, rev)
    if not con.in_transaction or rev is None or digest is None:
        raise ValueError("Approval binding unavailable")
    con.execute("INSERT INTO ai_approval_bindings VALUES(?,?,?)", (aid, rev, digest))


def current_binding(con, aid):
    rev = revision(con)
    if rev is None:
        return None
    row = con.execute("SELECT revision,digest FROM ai_approval_bindings WHERE approval_id=?", (aid,)).fetchone()
    if row is None or row[0] != rev or row[1] != _digest(con, aid, rev):
        return None
    return row


def bind_decision(con, aid, reviewer):
    row = current_binding(con, aid)
    if not con.in_transaction or row is None:
        return False
    con.execute("INSERT INTO ai_approval_decisions VALUES(?,?,?,?)", (aid, reviewer, *row))
    return True


def approved_binding(con, aid):
    row = current_binding(con, aid)
    if row is None:
        return False
    decision = con.execute("SELECT d.reviewer,d.revision,d.digest FROM ai_approval_decisions d JOIN ai_admin_approvals p ON p.id=d.approval_id AND p.reviewed_by=d.reviewer AND p.requested_by=d.reviewer WHERE p.id=? AND p.status='approved'", (aid,)).fetchone()
    return bool(decision and decision[1:] == row)

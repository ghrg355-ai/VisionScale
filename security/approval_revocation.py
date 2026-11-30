"""Invalidate unused approvals after authority is withdrawn."""


def revoke_unexecuted(con, capabilities=None):
    """Caller owns the transaction; retain executed approval history."""
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "ai_admin_approvals" not in tables:
        return 0
    sql = "UPDATE ai_admin_approvals SET status='rejected' WHERE status='approved'"
    args = ()
    if "ai_admin_execution" in tables:
        sql += " AND NOT EXISTS (SELECT 1 FROM ai_admin_execution e WHERE e.approval_id=ai_admin_approvals.id)"
    if capabilities is not None:
        args = tuple(sorted(set(capabilities)))
        if not args:
            return 0
        sql += " AND capability IN (" + ",".join("?" for _ in args) + ")"
    return con.execute(sql, args).rowcount

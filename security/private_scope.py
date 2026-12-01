"""Database-level eligibility for the single human administrator."""

def main_admin_session(con, token_hash, now):
    return con.execute(
        "SELECT a.id,a.username,a.role FROM auth_sessions s "
        "JOIN auth_accounts a ON a.id=s.account_id "
        "JOIN main_admin_identity m ON m.account_id=a.id "
        "WHERE m.id=1 AND s.token_hash=? AND s.expires>? "
        "AND a.disabled=0 AND a.role='admin'", (token_hash, now)
    ).fetchone()


def is_main_admin(con, account_id):
    return con.execute(
        "SELECT 1 FROM main_admin_identity m JOIN auth_accounts a ON a.id=m.account_id "
        "WHERE m.id=1 AND a.id=? AND a.role='admin' AND a.disabled=0", (account_id,)
    ).fetchone() is not None


def bind_legacy_main_admin(con):
    """Bind only an unambiguous legacy Admin; preserve any existing binding."""
    con.execute(
        "INSERT OR IGNORE INTO main_admin_identity "
        "SELECT 1,MIN(id) FROM auth_accounts WHERE role='admin' "
        "HAVING COUNT(*)=1 AND MIN(disabled)=0"
    )


def session_allows_write(con, token_hash, account_id, now):
    """Recheck the same session inside the caller's BEGIN IMMEDIATE transaction."""
    if not con.in_transaction:
        raise RuntimeError("Session revalidation requires a write transaction")
    if not isinstance(token_hash, str) or not token_hash:
        return False
    session = main_admin_session(con, token_hash, now)
    return session is not None and session[0] == account_id

"""Atomic, local-only singleton administrator bootstrap."""


def bootstrap_main_admin(con, password_hash):
    """Create and bind the first Admin, or leave the database unchanged."""
    if con.in_transaction:
        raise RuntimeError("Bootstrap requires a clean connection")
    if not isinstance(password_hash, str) or not password_hash:
        raise ValueError("Password hash required")
    with con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT 1 FROM main_admin_identity LIMIT 1").fetchone() or con.execute(
            "SELECT 1 FROM auth_accounts WHERE role='admin' LIMIT 1"
        ).fetchone():
            raise RuntimeError("Main administrator already exists; use recovery")
        account = con.execute(
            "INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
            (password_hash,),
        ).lastrowid
        con.execute("INSERT INTO main_admin_identity(id,account_id) VALUES (1,?)", (account,))
        con.execute("INSERT INTO auth_events(account_id,event) VALUES (?,'bootstrap_admin')", (account,))
        return account

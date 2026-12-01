"""Shared delegated capability policy, not a grant of execution authority."""
CAPABILITIES = ("research", "draft_update", "diagnostics", "conversation_assistance")
PERSONALITIES = ("male", "female")


def delegated(con, capability):
    """Configured delegation; callers separately enforce active execution state."""
    if capability not in CAPABILITIES:
        return False
    return con.execute(
        "SELECT 1 FROM ai_admin_identity a JOIN ai_admin_permissions p ON p.capability=? "
        "WHERE a.id=1 AND a.enabled=1 AND p.enabled=1", (capability,)
    ).fetchone() is not None


def active_capability(con, account, capability, personality=None):
    """One policy for both personalities; never substitutes for task approval."""
    from security.private_scope import is_main_admin
    if personality is not None and personality not in PERSONALITIES:
        return False
    return (is_main_admin(con, account) and delegated(con, capability)
            and con.execute("SELECT 1 FROM ai_control WHERE id=1 AND paused=0").fetchone() is not None)

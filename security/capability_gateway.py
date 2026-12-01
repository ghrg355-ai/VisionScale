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


# The action/capability relationship is server-owned, not model-selected.
# Only the diagnostic executor exists. Research and update delegation
# permits proposals, not network access, installation or arbitrary code.
from types import MappingProxyType
OPERATIONS = MappingProxyType({
    "propose_research": "research",
    "propose_update": "draft_update",
    "propose_diagnostics": "diagnostics",
    "propose_conversation_assistance": "conversation_assistance",
    "conversation": "conversation_assistance",
    "execute_diagnostics": "diagnostics",
})
PROPOSAL_OPERATIONS = MappingProxyType({
    "research": "propose_research",
    "draft_update": "propose_update",
    "diagnostics": "propose_diagnostics",
    "conversation_assistance": "propose_conversation_assistance",
})


def operation_allowed(con, account, operation, capability, personality=None):
    """Check scope and current authority; never substitutes for approval."""
    if type(operation) is not str or type(capability) is not str:
        return False
    if OPERATIONS.get(operation) != capability:
        return False
    return active_capability(con, account, capability, personality)


def proposal_allowed(con, account, capability):
    if type(capability) is not str:
        return False
    return operation_allowed(con, account, PROPOSAL_OPERATIONS.get(capability), capability)


def execution_allowed(con, account, capability, approval_id):
    """Only the built-in read-only executor can be delegated."""
    if not con.in_transaction or type(approval_id) is not int or approval_id <= 0:
        return False
    if not operation_allowed(con, account, "execute_diagnostics", capability):
        return False
    from security.approval_binding import approved_binding
    row = con.execute("SELECT 1 FROM ai_admin_approvals WHERE id=? AND capability=? AND requested_by=? AND reviewed_by=? AND status='approved' AND NOT EXISTS (SELECT 1 FROM ai_admin_execution e WHERE e.approval_id=ai_admin_approvals.id)", (approval_id, capability, account, account)).fetchone()
    return bool(row and approved_binding(con, approval_id))

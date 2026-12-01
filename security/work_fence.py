"""Atomic invalidation of in-flight work when authority changes."""
def schema(con):
    # Installed after all existing queue, hierarchy and revision tables.
    # Retain terminal history; old unversioned work must be resubmitted.
    first = not con.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' AND name='p02_invalidate_work_revision'").fetchone()
    invalidate = """
        UPDATE messaging_jobs SET status='cancelled',response=NULL,updated_at=CURRENT_TIMESTAMP
          WHERE status IN ('queued','processing');
        UPDATE private_research_jobs SET status='failed',updated_at=CURRENT_TIMESTAMP
          WHERE status IN ('queued','running');
        UPDATE private_research_schedules SET status='paused' WHERE status='active';
    """
    con.execute("CREATE TRIGGER IF NOT EXISTS p02_invalidate_work_revision AFTER UPDATE OF revision ON ai_permission_revision WHEN OLD.revision IS NOT NEW.revision BEGIN "+invalidate+" END")
    con.execute("CREATE TRIGGER IF NOT EXISTS p02_invalidate_work_missing_revision AFTER DELETE ON ai_permission_revision BEGIN "+invalidate+" END")
    for table, events in (
        ('ai_control', {'UPDATE': 'OLD.paused IS NOT NEW.paused', 'INSERT': '', 'DELETE': ''}),
        ('main_admin_identity', {'UPDATE': 'OLD.account_id IS NOT NEW.account_id', 'INSERT': '', 'DELETE': ''}),
        ('auth_accounts', {'UPDATE': "(OLD.role='admin' OR NEW.role='admin') AND (OLD.disabled IS NOT NEW.disabled OR OLD.role IS NOT NEW.role)", 'DELETE': "OLD.role='admin'"}),
    ):
        for event, condition in events.items():
            when = ' WHEN '+condition if condition else ''
            con.execute(f"CREATE TRIGGER IF NOT EXISTS p02_work_{table}_{event.lower()} AFTER {event} ON {table}{when} BEGIN UPDATE ai_permission_revision SET revision=revision+1 WHERE id=1; {invalidate} END")
    if first:
        # Do not silently reauthorize pre-upgrade queued work.
        for statement in invalidate.strip().split(';'):
            if statement.strip():
                con.execute(statement)

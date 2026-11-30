"""Persist cumulative output and observe cancellation."""
from contextlib import closing

def checkpoint(db,account,job,text):
    from private_ai.personalities.common_chat import active, target
    with closing(db()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        try: personality=target(con,account,job)
        except ValueError: return False
        if personality is not None and not active(con,account): return False
        return con.execute("UPDATE messaging_jobs SET response=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status='processing' AND EXISTS (SELECT 1 FROM auth_accounts WHERE id=messaging_jobs.account_id AND disabled=0 AND role='admin' AND EXISTS (SELECT 1 FROM main_admin_identity m WHERE m.account_id=messaging_jobs.account_id)) AND EXISTS (SELECT 1 FROM conversations WHERE id=messaging_jobs.conversation_id AND archived=0 AND EXISTS (SELECT 1 FROM conversation_metadata m WHERE m.conversation_id=messaging_jobs.conversation_id AND (m.owner_account_id IS NULL OR m.owner_account_id=messaging_jobs.account_id))) AND EXISTS (SELECT 1 FROM ai_control WHERE id=1 AND paused=0)",(text,job,account)).rowcount==1

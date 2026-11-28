"""Persist cumulative output and observe cancellation."""
from contextlib import closing

def checkpoint(db,account,job,text):
    with closing(db()) as con, con:
        return con.execute("UPDATE messaging_jobs SET response=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status='processing' AND EXISTS (SELECT 1 FROM auth_accounts WHERE id=messaging_jobs.account_id AND disabled=0 AND role='admin')",(text,job,account)).rowcount==1

"""Persist cumulative output and observe cancellation."""
from contextlib import closing
from backend.repositories.queue_authority import processing_allowed

def checkpoint(db,account,job,text):
    from private_ai.personalities.common_chat import active, target
    with closing(db()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        try: personality=target(con,account,job)
        except ValueError: return False
        if personality is not None and not active(con,account): return False
        if not processing_allowed(con,account,job): return False
        from private_ai.personalities.model_routing import bound_model
        try: bound_model(con,job)
        except ValueError: return False
        return con.execute("UPDATE messaging_jobs SET response=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status='processing'",(text,job,account)).rowcount==1

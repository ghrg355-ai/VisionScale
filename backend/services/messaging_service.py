"""Shared atomic queue claim and processing."""
from contextlib import closing
from flask import make_response
from backend.repositories.message_repository import read

def process(db,process_chat,account,job,stream=False):
    with closing(db()) as con, con:
        changed=con.execute("UPDATE messaging_jobs SET status='processing',attempts=attempts+1,updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status='queued' AND attempts<3 AND EXISTS (SELECT 1 FROM auth_accounts WHERE id=messaging_jobs.account_id AND disabled=0 AND role='admin' AND EXISTS (SELECT 1 FROM main_admin_identity m WHERE m.account_id=messaging_jobs.account_id))",(job,account)).rowcount
        row=read(con,account,job)
    if not row: return None,404
    if not changed: return row,409
    try:
        if stream:
            from private_ai.communication.token_streamer import stream_response
            from backend.services.streaming_service import checkpoint
            response=make_response(process_chat(row["prompt"],row["conversation_id"],lambda prompt,model: stream_response(prompt,model,lambda text: checkpoint(db,account,job,text),personality=row["personality"]),job_scope=(account,job)))
        else:
            response=make_response(process_chat(row["prompt"],row["conversation_id"],job_scope=(account,job)))
        data=response.get_json()
        status="completed" if response.status_code==200 and data.get("status")=="ok" else "failed"
        message=data.get("message",data.get("error","Processing failed"))
        request_id=data.get("request_id")
    except Exception:
        status,message,request_id="uncertain","Processing interrupted; manual review required",None
    with closing(db()) as con, con:
        con.execute("UPDATE messaging_jobs SET status=?,response=CASE WHEN status='processing' AND ?='uncertain' THEN COALESCE(response,?) ELSE ? END,request_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status='processing'",(status,status,message,message,request_id,job,account))
        row=read(con,account,job)
    return row,200

def recover(db):
    # Never replay an ambiguous model call automatically.
    with closing(db()) as con, con:
        con.execute("UPDATE messaging_jobs SET status='uncertain',response=COALESCE(response,'Interrupted processing; manual review required'),updated_at=CURRENT_TIMESTAMP WHERE status='processing' AND updated_at < datetime('now','-10 minutes')")

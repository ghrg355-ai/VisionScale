"""Explicit private worker: python -m workers.messaging_worker."""
import time
from contextlib import closing
from app import app, db, process_chat
from backend.services.messaging_service import process, recover
from security.admin_hierarchy import dispatch_approved

from backend.controllers.generated_documents import cleanup_generated
_last_cleanup=0.0
def tick():
    global _last_cleanup
    if time.monotonic()-_last_cleanup>=60 or not _last_cleanup:
        cleanup_generated(db)
        _last_cleanup=time.monotonic()
    recover(db)
    dispatched=dispatch_approved(db)
    with closing(db()) as con:
        row=con.execute("SELECT j.account_id,j.id FROM messaging_jobs j JOIN auth_accounts a ON a.id=j.account_id WHERE j.status='queued' AND j.attempts<3 AND a.disabled=0 AND a.role='admin' AND EXISTS (SELECT 1 FROM main_admin_identity m WHERE m.account_id=a.id) ORDER BY j.created_at,j.id LIMIT 1").fetchone()
    if not row: return dispatched
    with app.app_context():
        process(db,process_chat,*row,stream=True)
    return True

if __name__=="__main__":
    while True:
        if not tick(): time.sleep(1)

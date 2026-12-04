"""Immutable proposals recorded by Admin; these records grant no permission."""
import hashlib
import json
import secrets

TARGETS=("male","female","website","admin_dashboard")

def schema(con):
    con.execute("""CREATE TABLE IF NOT EXISTS ai_upgrade_chat_drafts (
        id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id),
        account_id INTEGER NOT NULL REFERENCES auth_accounts(id),
        payload TEXT NOT NULL, digest TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(account_id,conversation_id,digest))""")
    con.execute("""CREATE TRIGGER IF NOT EXISTS fixed_ai_upgrade_chat_draft
        BEFORE UPDATE ON ai_upgrade_chat_drafts BEGIN
        SELECT RAISE(ABORT,'Upgrade chat drafts are immutable'); END""")

def list_drafts(con,cid,account):
    return [decode(row) for row in con.execute("""SELECT id,payload,digest,created_at
        FROM ai_upgrade_chat_drafts WHERE conversation_id=? AND account_id=?
        ORDER BY rowid DESC LIMIT 40""",(cid,account))]

def decode(row):
    key,payload,digest,created=row
    return dict(id=key,digest=digest,created_at=created,status="draft",**json.loads(payload))

def record(con,cid,account,request_id,target,limits):
    if not con.in_transaction or target not in TARGETS:
        raise ValueError("Invalid draft")
    pair=con.execute("""SELECT c.peer_sender,c.personality,substr(origin.response,1,4000),substr(c.response,1,4000)
        FROM communications c
        JOIN conversation_messages m ON m.request_id=c.request_id
        JOIN messaging_jobs j ON j.request_id=c.request_id AND j.conversation_id=m.conversation_id
        JOIN peer_message_jobs p ON p.job_id=j.id AND p.sender=c.peer_sender
        JOIN conversation_messages om ON om.conversation_id=m.conversation_id AND om.request_id=p.source_request_id
        JOIN communications origin ON origin.request_id=om.request_id
        WHERE c.request_id=? AND m.conversation_id=? AND j.account_id=? AND j.status='completed'
        AND c.status='ok' AND origin.status='ok' AND c.peer_sender IN ('male','female')
        AND c.personality IN ('male','female') AND c.personality<>c.peer_sender""",
        (request_id,cid,account)).fetchone()
    if not pair:
        return None
    proposer,reviewer,proposed_text,review_text=pair
    if target in ("male","female") and proposer!=target:
        raise ValueError("Select the proposing AI for a personality upgrade")
    implementer=reviewer if target in ("male","female") else proposer
    data=dict(source_request_id=request_id,target=target,proposer=proposer,reviewer=reviewer,
              implementer=implementer,limits=limits,proposal_excerpt=proposed_text,review_excerpt=review_text)
    payload=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    digest=hashlib.sha256(payload.encode("utf-8")).hexdigest()
    con.execute("""INSERT OR IGNORE INTO ai_upgrade_chat_drafts(id,conversation_id,account_id,payload,digest)
        VALUES(?,?,?,?,?)""",(secrets.token_hex(16),cid,account,payload,digest))
    return decode(con.execute("""SELECT id,payload,digest,created_at FROM ai_upgrade_chat_drafts
        WHERE conversation_id=? AND account_id=? AND digest=?""",(cid,account,digest)).fetchone())

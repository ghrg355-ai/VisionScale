"""Immutable proposals recorded by Admin; these records grant no permission."""
import hashlib
import json
import secrets
import re
from urllib.parse import urlsplit

TARGETS=("male","female","website","admin_dashboard")

def schema(con):
    from private_ai.personalities import upgrade_development
    upgrade_development.schema(con)
    con.execute("""CREATE TABLE IF NOT EXISTS ai_upgrade_chat_drafts (
        id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id),
        account_id INTEGER NOT NULL REFERENCES auth_accounts(id),
        payload TEXT NOT NULL, digest TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(account_id,conversation_id,digest))""")
    con.execute("""CREATE TRIGGER IF NOT EXISTS fixed_ai_upgrade_chat_draft
        BEFORE UPDATE ON ai_upgrade_chat_drafts BEGIN
        SELECT RAISE(ABORT,'Upgrade chat drafts are immutable'); END""")

    con.execute("""CREATE TABLE IF NOT EXISTS ai_upgrade_research_scope (
        draft_id TEXT PRIMARY KEY REFERENCES ai_upgrade_chat_drafts(id),
        job_id TEXT UNIQUE NOT NULL REFERENCES private_research_jobs(id),
        topic TEXT NOT NULL, hosts TEXT NOT NULL)""")
    con.execute("""CREATE TRIGGER IF NOT EXISTS fixed_ai_upgrade_research_scope
        BEFORE UPDATE ON ai_upgrade_research_scope BEGIN
        SELECT RAISE(ABORT,'Upgrade research scopes are immutable'); END""")

def list_drafts(con,cid,account):
    drafts=[decode(row) for row in con.execute("""SELECT id,payload,digest,created_at
        FROM ai_upgrade_chat_drafts WHERE conversation_id=? AND account_id=?
        ORDER BY rowid DESC LIMIT 40""",(cid,account))]
    from private_ai.personalities import upgrade_development
    for draft in drafts:
        plan=upgrade_development.latest_plan(con,draft['id'],account)
        if plan:
            draft['development']=plan
        row=con.execute("""SELECT j.id,j.status,j.draft_id,s.topic,s.hosts FROM ai_upgrade_research_scope s
            JOIN private_research_jobs j ON j.id=s.job_id WHERE s.draft_id=? AND j.owner_id=?""",
            (draft["id"],str(account))).fetchone()
        if row:
            draft["research"]=dict(job_id=row[0],status=row[1],report_id=row[2],topic=row[3],hosts=json.loads(row[4]))
    return drafts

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


def normalize_research_scope(topic,hosts):
    if not isinstance(topic,str) or not 1<=len(topic.strip())<=500 or any(ord(char)<32 for char in topic):
        raise ValueError("Enter a single public research topic")
    if not isinstance(hosts,list) or not 1<=len(hosts)<=5 or any(not isinstance(h,str) for h in hosts):
        raise ValueError("Enter one to five allowed domains")
    clean=sorted(set(h.lower().strip() for h in hosts))
    pattern=r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*\.[a-z]{2,63}"
    if any(len(host)>253 or not re.fullmatch(pattern,host) or host.endswith((".local",".internal",".localhost",".test")) for host in clean):
        raise ValueError("Use public domain names without URLs or paths")
    return topic.strip(),clean

def approve_research(con,cid,account,did,digest,topic,hosts):
    from private_ai.research.job_queue import enqueue_locked
    topic,hosts=normalize_research_scope(topic,hosts)
    draft=con.execute("""SELECT digest FROM ai_upgrade_chat_drafts WHERE id=? AND conversation_id=? AND account_id=?""",
        (did,cid,account)).fetchone()
    if not draft:
        return None
    if digest!=draft[0]:
        raise ValueError("Draft changed; reopen it before approving")
    serialized=json.dumps(hosts,separators=(",",":"))
    previous=con.execute("SELECT job_id,topic,hosts FROM ai_upgrade_research_scope WHERE draft_id=?",(did,)).fetchone()
    if previous:
        if tuple(previous[1:])!=(topic,serialized):
            raise ValueError("This draft already has an approval. Save a revised draft for a new scope.")
        return previous[0]
    jid=enqueue_locked(con,str(account),{"command":"research","topic":topic})
    con.execute("INSERT INTO ai_upgrade_research_scope VALUES(?,?,?,?)",(did,jid,topic,serialized))
    return jid

def job_scope(con,job):
    # Standalone research workers/tests can run without the private chat schema.
    if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_upgrade_research_scope'").fetchone():
        return None
    row=con.execute("""SELECT s.topic,s.hosts,d.conversation_id,d.account_id
        FROM ai_upgrade_research_scope s JOIN ai_upgrade_chat_drafts d ON d.id=s.draft_id WHERE s.job_id=?""",
        (job,)).fetchone()
    return (row[0],tuple(json.loads(row[1])),row[2],row[3]) if row else None

def allowed_source(url,hosts):
    try:
        parsed=urlsplit(url)
        return (parsed.scheme=="https" and parsed.hostname in hosts
                and not parsed.username and not parsed.password and parsed.port in (None,443))
    except (ValueError,TypeError):
        return False

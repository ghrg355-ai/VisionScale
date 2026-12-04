"""Owner-reviewed development plans, not executable capability grants."""
import hashlib
import json
import re
import secrets

from private_ai.knowledge.reviewed_research import evidence_snapshot
from security.approval_binding import revision

def schema(con):
    con.execute("""CREATE TABLE IF NOT EXISTS ai_upgrade_development_plans (
        id TEXT PRIMARY KEY, draft_id TEXT NOT NULL REFERENCES ai_upgrade_chat_drafts(id),
        payload TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(draft_id,digest))""")
    con.execute("""CREATE TABLE IF NOT EXISTS ai_upgrade_development_reviews (
        id INTEGER PRIMARY KEY, plan_id TEXT NOT NULL REFERENCES ai_upgrade_development_plans(id),
        reviewer INTEGER NOT NULL REFERENCES auth_accounts(id), decision TEXT NOT NULL
        CHECK(decision IN ('approve','revoke')), revision INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(plan_id,decision))""")
    for table in ("ai_upgrade_development_plans","ai_upgrade_development_reviews"):
        con.execute(f"""CREATE TRIGGER IF NOT EXISTS fixed_{table} BEFORE UPDATE ON {table}
            BEGIN SELECT RAISE(ABORT,'Development review records are immutable'); END""")

def _digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def _completed_research(con,did,cid,account):
    row=con.execute("""SELECT j.draft_id,d.digest,d.payload,j.id
        FROM ai_upgrade_chat_drafts d JOIN ai_upgrade_research_scope s ON s.draft_id=d.id
        JOIN private_research_jobs j ON j.id=s.job_id
        WHERE d.id=? AND d.conversation_id=? AND d.account_id=? AND j.owner_id=?
        AND j.status='completed' AND j.draft_id IS NOT NULL""",
        (did,cid,account,str(account))).fetchone()
    if row is None:
        return None
    report=evidence_snapshot(con,str(account),row[0])
    if not report or not report["sources"]:
        return None
    return row[0],row[1],json.loads(row[2]),row[3],_digest(report)

def _text(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=2000:
        raise ValueError("Describe the changes, tests and rollback")
    return value.strip()

def _files(value):
    if not isinstance(value,list) or not 1<=len(value)<=15:
        raise ValueError("Choose one to 15 exact repository-relative files")
    if any(not isinstance(p,str) or len(p)>200 or
           not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*(?:/[A-Za-z0-9][A-Za-z0-9_.-]*)*",p)
           for p in value):
        raise ValueError("Use exact repository-relative file paths without wildcards")
    return sorted(set(value))

def latest_plan(con,did,account):
    row=con.execute("""SELECT p.id,p.payload,p.digest,p.created_at,d.conversation_id FROM ai_upgrade_development_plans p
        JOIN ai_upgrade_chat_drafts d ON d.id=p.draft_id AND d.account_id=?
        WHERE p.draft_id=? ORDER BY p.rowid DESC LIMIT 1""",(account,did)).fetchone()
    if not row:
        return None
    key,payload,digest,created,cid=row
    plan=json.loads(payload)
    decision=con.execute("""SELECT decision,revision FROM ai_upgrade_development_reviews
        WHERE plan_id=? ORDER BY id DESC LIMIT 1""",(key,)).fetchone()
    state="awaiting_review"
    if decision:
        if decision[0]=="revoke":
            state="revoked"
        else:
            try:
                scope=_completed_research(con,did,cid,account)
            except ValueError:
                scope=None
            unchanged=bool(scope and scope[0]==plan["report_id"] and scope[4]==plan["evidence_digest"])
            state="approved_for_staging" if unchanged and revision(con)==decision[1] else "expired"
    return dict(id=key,digest=digest,created_at=created,status=state,**plan)

def create(con,cid,account,did,digest,files,changes,tests,rollback):
    scope=_completed_research(con,did,cid,account)
    if scope is None:
        raise ValueError("A completed research report is required")
    report_id,draft_digest,draft,research_id,evidence_digest=scope
    if digest!=draft_digest:
        raise ValueError("Draft version changed")
    data=dict(draft_digest=draft_digest,report_id=report_id,research_id=research_id,evidence_digest=evidence_digest,
              target=draft["target"],implementer=draft["implementer"],limits=draft["limits"],files=_files(files),
              changes=_text(changes),tests=_text(tests),rollback=_text(rollback))
    canonical=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    new_digest=_digest(data)
    old=con.execute("SELECT id FROM ai_upgrade_development_plans WHERE draft_id=? AND digest=?",(did,new_digest)).fetchone()
    if old:
        current=latest_plan(con,did,account)
        if current["id"]!=old[0]:
            raise ValueError("That version is superseded; submit a new plan")
        return current
    con.execute("INSERT INTO ai_upgrade_development_plans(id,draft_id,payload,digest) VALUES(?,?,?,?)",
                (secrets.token_hex(16),did,canonical,new_digest))
    return latest_plan(con,did,account)

def decide(con,cid,account,did,pid,digest,action):
    current=latest_plan(con,did,account)
    if not current or current["id"]!=pid or current["digest"]!=digest:
        raise ValueError("Only the exact latest plan can be reviewed")
    if action=="approve":
        scope=_completed_research(con,did,cid,account)
        if not scope or scope[0]!=current["report_id"] or scope[1]!=current["draft_digest"] or scope[4]!=current["evidence_digest"]:
            raise ValueError("Research evidence changed; submit a new development plan")
        if current["status"] not in ("awaiting_review","approved_for_staging"):
            raise ValueError("This plan needs a fresh revision before approval")
    elif action!="revoke" or current["status"] not in ("approved_for_staging","expired","revoked"):
        raise ValueError("No development approval to revoke")
    rev=revision(con)
    if rev is None:
        raise ValueError("Approval policy unavailable")
    con.execute("""INSERT OR IGNORE INTO ai_upgrade_development_reviews(plan_id,reviewer,decision,revision)
        VALUES(?,?,?,?)""",(pid,account,action,rev))
    return latest_plan(con,did,account)

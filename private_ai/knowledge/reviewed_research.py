"""Research knowledge lifecycle. Approval must be called by authenticated admin routes."""
from uuid import uuid4
from datetime import datetime, timezone, timedelta
import unicodedata
import json
from .research_store import get_draft, _identifier, _digest, _canonical
from private_ai.research.read_snapshot import read_snapshot

def evidence_snapshot(con, owner, draft_id):
    """Read report and evidence in one snapshot, including nested callers."""
    with read_snapshot(con):
        return _evidence_snapshot(con, owner, draft_id)


def _evidence_snapshot(con, owner, draft_id):
    draft = get_draft(con, owner, draft_id)
    if draft is None:
        return None
    refs = {r["reference"]: r for r in draft["report"]["references"]}
    sources = []
    for ref,url,title,body,digest in con.execute(
        "SELECT reference,url,title,source_text,exact_source_sha256 FROM research_draft_sources "
        "WHERE owner_id=? AND draft_id=? ORDER BY reference",(owner,draft_id)):
        expected = refs.pop(ref,None)
        if not expected or _digest(body)!=digest or (url,title,digest)!=(
            expected["url"],expected["title"],expected["exact_source_sha256"]):
            raise ValueError("Source integrity mismatch")
        sources.append(dict(reference=ref,url=url,title=title,text=body,exact_source_sha256=digest))
    if refs:
        raise ValueError("Missing source evidence")
    return dict(draft=draft,sources=sources)

def _category(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=100:
        raise ValueError("Invalid category")
    return value.strip()

def _begin(con):
    if con.in_transaction or con.execute("PRAGMA foreign_keys").fetchone()[0]!=1:
        raise RuntimeError("Clean foreign-key-enabled connection required")
    con.execute("BEGIN IMMEDIATE")

def categorize(con,owner,draft_id,category):
    with con:
        _begin(con)
        if evidence_snapshot(con,owner,draft_id) is None:
            return False
        con.execute("UPDATE research_drafts SET category=? WHERE owner_id=? AND id=?",
                    (_category(category),owner,draft_id))
        return True

def search_drafts(con,owner,query="",category=None):
    _identifier(owner)
    if not isinstance(query,str) or len(query)>500:
        raise ValueError("Invalid query")
    if category is not None:
        category=_category(category)
    return [dict(id=i,question=q,category=c,status=s,created_at=t) for i,q,c,s,t in con.execute(
        "SELECT id,question,category,status,created_at FROM research_drafts WHERE owner_id=? "
        "AND instr(lower(question),lower(?))>0 AND (? IS NULL OR category=?) "
        "ORDER BY created_at DESC,id DESC LIMIT 100",(owner,query,category,category))]

def approve_claim(con,owner,draft_id,candidate_id,report_sha256,review_note,category,parent_id=None):
    """Explicit human review, not automatic factual verification."""
    if not isinstance(review_note,str) or not 1<=len(review_note.strip())<=2000:
        raise ValueError("Review note required")
    category=_category(category)
    with con:
        _begin(con)
        if not con.execute("SELECT 1 FROM auth_accounts a JOIN main_admin_identity m ON m.account_id=a.id "
                           "WHERE CAST(a.id AS TEXT)=? AND a.role='admin' AND a.disabled=0",(owner,)).fetchone():
            raise PermissionError("Administrator required")
        snapshot=evidence_snapshot(con,owner,draft_id)
        if snapshot is None:
            return None
        draft=snapshot["draft"]
        if draft["status"]!="awaiting_review" or draft["report"]["report_sha256"]!=report_sha256:
            raise ValueError("Stale or rejected draft")
        claim=next((c for c in draft["report"]["claims"] if c["candidate"]["candidate_id"]==candidate_id),None)
        if claim is None:
            raise ValueError("Unknown claim")
        candidate=claim["candidate"]
        source=next(s for s in snapshot["sources"] if s["reference"]==candidate["reference"])
        content=candidate["quote"]
        if source["text"][candidate["start"]:candidate["end"]]!=content:
            raise ValueError("Claim span mismatch")
        digest=_digest(" ".join(unicodedata.normalize("NFKC",content).casefold().split()))
        version=1
        if parent_id is not None:
            _identifier(parent_id)
            parent=con.execute("SELECT version FROM research_knowledge_versions WHERE owner_id=? AND id=? AND revoked_at IS NULL",
                               (owner,parent_id)).fetchone()
            if parent is None:
                raise ValueError("Unavailable parent version")
            version=parent[0]+1
            con.execute("UPDATE research_knowledge_versions SET revoked_at=CURRENT_TIMESTAMP, revocation_reason='Superseded by approved correction' WHERE owner_id=? AND id=?",(owner,parent_id))
        if con.execute("SELECT 1 FROM research_knowledge_versions WHERE owner_id=? AND content_sha256=? AND version=?",
                       (owner,digest,version)).fetchone():
            raise ValueError("Knowledge version already exists; review existing history")
        if con.execute("SELECT 1 FROM research_knowledge_versions WHERE owner_id=? AND content_sha256=? AND revoked_at IS NULL",(owner,digest)).fetchone():
            raise ValueError("Duplicate active knowledge")
        kid=uuid4().hex
        citations=[dict(reference=source["reference"],url=source["url"],exact_source_sha256=source["exact_source_sha256"])]
        con.execute("INSERT INTO research_knowledge_versions(id,owner_id,draft_id,candidate_id,report_sha256,content,content_sha256,category,citations_json,review_note,version,parent_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (kid,owner,draft_id,candidate_id,report_sha256,content,digest,category,_canonical(citations),review_note.strip(),version,parent_id))
        return kid

def search_reviewed(con,owner,query="",include_history=False,*,category=None,limit=100):
    """Read knowledge, reports and source evidence from one consistent view."""
    with read_snapshot(con):
        return _search_reviewed(con,owner,query,include_history,category=category,limit=limit)


def _search_reviewed(con,owner,query="",include_history=False,*,category=None,limit=100):
    _identifier(owner)
    if not isinstance(query,str) or len(query)>500:
        raise ValueError("Invalid query")
    if type(include_history) is not bool or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid retrieval filter")
    if category is not None:
        category=_category(category)
    entries=[]
    for i,c,cat,cites,v,p,r,digest,did,cid,report_hash,note,created,reason in con.execute(
        "SELECT id,content,category,citations_json,version,parent_id,revoked_at,content_sha256,draft_id,candidate_id,report_sha256,review_note,created_at,revocation_reason FROM research_knowledge_versions "
        "WHERE owner_id=? AND (? OR revoked_at IS NULL) AND instr(lower(content||' '||category),lower(?))>0 "
        "AND (? IS NULL OR category=?) ORDER BY created_at DESC,id DESC LIMIT ?",
        (owner,int(include_history),query,category,category,limit)):
        entries.append(_verified_entry(con,owner,(i,c,cat,cites,v,p,r,digest,did,cid,report_hash,note,created,reason)))
    return entries


def _verified_entry(con,owner,row):
    i,c,cat,cites,v,p,r,digest,did,cid,report_hash,note,created,reason=row
    if _digest(" ".join(unicodedata.normalize("NFKC",c).casefold().split()))!=digest:
        raise ValueError("Reviewed knowledge integrity mismatch")
    snapshot=evidence_snapshot(con,owner,did)
    if snapshot is None or snapshot["draft"]["report"]["report_sha256"]!=report_hash:
        raise ValueError("Reviewed knowledge provenance mismatch")
    claim=next((item["candidate"] for item in snapshot["draft"]["report"]["claims"]
                if item["candidate"]["candidate_id"]==cid),None)
    if claim is None:
        raise ValueError("Reviewed knowledge claim unavailable")
    source=next((item for item in snapshot["sources"] if item["reference"]==claim["reference"]),None)
    if source is None or claim["quote"]!=c or source["text"][claim["start"]:claim["end"]]!=c:
        raise ValueError("Reviewed knowledge evidence mismatch")
    citations=json.loads(cites)
    if citations!=[dict(reference=source["reference"],url=source["url"],exact_source_sha256=source["exact_source_sha256"])]:
        raise ValueError("Reviewed knowledge citation mismatch")
    if (p is None and v != 1) or (p is not None and (v <= 1 or not con.execute(
            "SELECT 1 FROM research_knowledge_versions WHERE owner_id=? AND id=? AND version=? AND revoked_at IS NOT NULL",
            (owner,p,v-1)).fetchone())):
        raise ValueError("Knowledge version lineage mismatch")
    return dict(id=i,content=c,category=cat,citations=citations,version=v,parent_id=p,revoked_at=r,
                        review_note=note,created_at=created,revocation_reason=reason)


def verify_knowledge_history(con):
    """Verify every historical entry, including revoked records; support pre-014 backups."""
    with read_snapshot(con):
        columns={row[1] for row in con.execute("PRAGMA table_info(research_knowledge_versions)")}
        reason="revocation_reason" if "revocation_reason" in columns else "NULL"
        if con.execute("SELECT 1 FROM research_knowledge_versions WHERE parent_id IS NOT NULL "
                       "GROUP BY parent_id HAVING count(*)>1 LIMIT 1").fetchone():
            raise ValueError("Branched knowledge version history")
        for row in con.execute("SELECT owner_id,id,content,category,citations_json,version,parent_id,revoked_at,"
                               "content_sha256,draft_id,candidate_id,report_sha256,review_note,created_at,"+reason+
                               " FROM research_knowledge_versions ORDER BY owner_id,version,id"):
            _verified_entry(con,row[0],tuple(row[1:]))


def revoke_knowledge(con,owner,kid,reason):
    """Withdraw active knowledge without destroying its review or source evidence."""
    _identifier(owner)
    _identifier(kid)
    if not isinstance(reason,str) or not 1<=len(reason.strip())<=2000:
        raise ValueError("Revocation reason required")
    with con:
        _begin(con)
        if not con.execute("SELECT 1 FROM auth_accounts a JOIN main_admin_identity m ON m.account_id=a.id "
                           "WHERE CAST(a.id AS TEXT)=? AND a.role='admin' AND a.disabled=0",(owner,)).fetchone():
            raise PermissionError("Administrator required")
        row=con.execute("SELECT revoked_at FROM research_knowledge_versions WHERE owner_id=? AND id=?",
                        (owner,kid)).fetchone()
        if row is None:
            return False
        if row[0] is not None:
            raise ValueError("Knowledge already inactive")
        con.execute("UPDATE research_knowledge_versions SET revoked_at=CURRENT_TIMESTAMP, revocation_reason=? "
                    "WHERE owner_id=? AND id=?",(reason.strip(),owner,kid))
        return True


def purge_old_drafts(con,owner,days):
    _identifier(owner)
    if type(days) is not int or not 30<=days<=3650:
        raise ValueError("Retention must be 30–3650 days")
    cutoff=(datetime.now(timezone.utc)-timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    with con:
        _begin(con)
        return con.execute("DELETE FROM research_drafts WHERE owner_id=? AND created_at<? "
                           "AND NOT EXISTS(SELECT 1 FROM research_knowledge_versions k WHERE k.draft_id=research_drafts.id) "
                           "AND NOT EXISTS(SELECT 1 FROM research_skill_proposals p WHERE p.draft_id=research_drafts.id)",
                           (owner,cutoff)).rowcount

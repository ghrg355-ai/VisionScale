"""Worker entry point; no network activity in request handlers."""
from uuid import uuid4
from private_ai.knowledge.research_store import save_draft_locked
from .admin_commands import dispatch_command
from security.research_manifest import current_job, schedule_matches
from security.approval_binding import revision

def active_admin(con,owner):
    return bool(con.execute("SELECT 1 FROM auth_accounts a JOIN main_admin_identity m ON m.account_id=a.id WHERE CAST(a.id AS TEXT)=? AND a.role='admin' AND a.disabled=0",(owner,)).fetchone())

def research_allowed(con,owner):
    # Direct, explicitly confirmed human research is not delegated AI authority.
    return active_admin(con,owner) and revision(con) is not None and con.execute("SELECT 1 FROM ai_control WHERE id=1 AND paused=0").fetchone() is not None


def enqueue_locked(con,owner,intent):
    if not con.in_transaction or intent["command"] not in ("research","skill-research"):
        raise ValueError("Invalid research job")
    if not research_allowed(con,owner):
        raise PermissionError("Research unavailable")
    _expire_locked(con)
    if con.execute("SELECT count(*) FROM private_research_jobs WHERE owner_id=? AND status IN ('queued','running')",(owner,)).fetchone()[0]>=5:
        raise ValueError("Research queue full")
    jid=uuid4().hex
    con.execute("INSERT INTO private_research_jobs(id,owner_id,command,topic) VALUES(?,?,?,?)",(jid,owner,intent["command"],intent["topic"]))
    return jid

def enqueue(con,owner,intent):
    with con:
        con.execute("BEGIN IMMEDIATE")
        return enqueue_locked(con,owner,intent)

def get_job(con,owner,jid):
    row=con.execute("SELECT id,command,topic,status,draft_id,created_at,updated_at FROM private_research_jobs WHERE owner_id=? AND id=?",(owner,jid)).fetchone()
    return dict(zip(("id","command","topic","status","draft_id","created_at","updated_at"),row)) if row else None

# Conservative maximum runtime; expired work is failed, never automatically retried.
MAX_JOB_AGE_SECONDS=3600

def expire_interrupted_jobs(con):
    """Release abandoned queue slots without resurrecting expired work."""
    with con:
        con.execute("BEGIN IMMEDIATE")
        return _expire_locked(con)

def _expire_locked(con):
    return con.execute("UPDATE private_research_jobs SET status='failed',updated_at=CURRENT_TIMESTAMP WHERE status='running' AND updated_at<=datetime('now',?)",("-"+str(MAX_JOB_AGE_SECONDS)+" seconds",)).rowcount

def run_one(con,*,provider,fetcher,allow_network=False):
    from private_ai.personalities.upgrade_drafts import job_scope,allowed_source
    from private_ai.personalities.collaboration import owned
    if allow_network is not True:
        raise PermissionError("Network worker disabled")
    with con:
        con.execute("BEGIN IMMEDIATE")
        _expire_locked(con)
        row=con.execute("SELECT id,owner_id,command,topic FROM private_research_jobs WHERE status='queued' ORDER BY created_at,id LIMIT 1").fetchone()
        if not row:
            return None
        jid,owner,command,topic=row
        scope=job_scope(con,jid)
        schedule=con.execute("SELECT j.schedule_id,s.status FROM private_research_jobs j LEFT JOIN private_research_schedules s ON s.id=j.schedule_id AND s.owner_id=j.owner_id WHERE j.id=?",(jid,)).fetchone()
        if not research_allowed(con,owner) or not current_job(con,jid) or (schedule[0] is not None and (schedule[1]!="active" or not schedule_matches(con,schedule[0]))):
            con.execute("UPDATE private_research_jobs SET status='failed',updated_at=CURRENT_TIMESTAMP WHERE id=?",(jid,))
            return jid
        con.execute("UPDATE private_research_jobs SET status='running',updated_at=CURRENT_TIMESTAMP WHERE id=?",(jid,))
    def check_current():
        if scope and (job_scope(con,jid)!=scope or scope[0]!=topic or str(scope[3])!=owner or not owned(con,scope[2],scope[3])):
            raise PermissionError('Upgrade research scope no longer authorized')
        if not research_allowed(con,owner) or not current_job(con,jid) or (schedule[0] is not None and not schedule_matches(con,schedule[0])) or not con.execute("SELECT 1 FROM private_research_jobs j LEFT JOIN private_research_schedules s ON s.id=j.schedule_id AND s.owner_id=j.owner_id WHERE j.id=? AND j.owner_id=? AND j.status='running' AND (j.schedule_id IS NULL OR s.status='active')",(jid,owner)).fetchone():
            raise PermissionError("Research job no longer authorized")

    class GuardedProvider:
        def search(self,query,limit):
            check_current()
            if scope and query!=topic:
                raise PermissionError("Search topic not approved")
            return provider.search(query,limit)

    def guarded_fetch(url):
        check_current()
        if scope and not allowed_source(url,scope[1]):
            raise ValueError("Source not approved")
        def allowed_hop(candidate):
            check_current()
            return allowed_source(candidate,scope[1])
        result=fetcher(url,url_allowed=allowed_hop) if scope else fetcher(url)
        if scope and not allowed_source(result.source_url,scope[1]):
            raise ValueError("Retrieved source not approved")
        return result

    try:
        check_current()
        result=dispatch_command("/"+command+" "+topic,provider=GuardedProvider(),fetcher=guarded_fetch,allow_network=True)
        sources=result["report"]["sources"]
        if not sources:
            raise ValueError("No retrieved evidence")
        with con:
            con.execute("BEGIN IMMEDIATE")
            check_current()
            _expire_locked(con)
            current=con.execute("SELECT j.status,j.schedule_id,s.status FROM private_research_jobs j LEFT JOIN private_research_schedules s ON s.id=j.schedule_id AND s.owner_id=j.owner_id WHERE j.id=? AND j.owner_id=?",(jid,owner)).fetchone()
            if not current or current[0]!="running" or (current[1] is not None and current[2]!="active"):
                raise ValueError("Research job no longer authorized")
            did=save_draft_locked(con,owner,topic,sources,[])
            con.execute("UPDATE private_research_jobs SET status='completed',draft_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND status='running'",(did,jid))
    except Exception:
        with con:
            con.execute("UPDATE private_research_jobs SET status='failed',updated_at=CURRENT_TIMESTAMP WHERE id=? AND status='running'",(jid,))
    return jid

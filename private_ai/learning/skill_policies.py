"""Persistent, restrictive policies for installed bounded text skills."""
import json
from private_ai.knowledge.research_store import _canonical
from private_ai.knowledge.reviewed_research import _begin
from private_ai.research.job_queue import active_admin
from private_ai.research.read_snapshot import read_snapshot
from .skill_capabilities import validate_restrictions
from .skill_test_runner import OPERATIONS, MAX_INPUT, MAX_OUTPUT


def _default():
    return {"operations":sorted(OPERATIONS),"max_input":MAX_INPUT,"max_output":MAX_OUTPUT}


def _load_current(con,owner,name):
    row=con.execute("SELECT policy_json,revision FROM research_skill_policies WHERE owner_id=? AND skill_name=?",
                    (owner,name)).fetchone()
    if row is None:
        raise ValueError("Skill policy unavailable")
    raw,revision=row
    policy=validate_restrictions(json.loads(raw))
    if _canonical(policy)!=raw or type(revision) is not int or revision<0:
        raise ValueError("Invalid stored skill policy")
    return {"policy":policy,"revision":revision}


def _append_history(con,owner,name,revision,policy,event):
    con.execute("INSERT INTO research_skill_policy_history(owner_id,skill_name,revision,policy_json,event) VALUES(?,?,?,?,?)",
                (owner,name,revision,_canonical(policy),event))


def load_policy(con,owner,name):
    current=_load_current(con,owner,name)
    tail=con.execute("SELECT revision,policy_json FROM research_skill_policy_history WHERE owner_id=? AND skill_name=? ORDER BY revision DESC LIMIT 1",
                     (owner,name)).fetchone()
    if not tail or tuple(tail)!=(current["revision"],_canonical(current["policy"])):
        raise ValueError("Skill policy history mismatch")
    return current


def ensure_policy_locked(con,owner,name):
    """Initialize only a genuinely new skill; never silently reset a missing policy."""
    if not con.in_transaction:
        raise RuntimeError("Active transaction required")
    if not con.execute("SELECT 1 FROM research_skill_policies WHERE owner_id=? AND skill_name=?",
                       (owner,name)).fetchone():
        if con.execute("SELECT 1 FROM research_skill_installations WHERE owner_id=? AND skill_name=?",
                       (owner,name)).fetchone():
            raise ValueError("Skill policy unavailable")
        con.execute("INSERT INTO research_skill_policies(owner_id,skill_name,policy_json) VALUES(?,?,?)",
                    (owner,name,_canonical(_default())))
        _append_history(con,owner,name,0,_default(),"created")
    return load_policy(con,owner,name)


def get_policy(con,owner,name):
    with read_snapshot(con):
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        return load_policy(con,owner,name)


def update_policy(con,owner,name,policy,expected_revision):
    policy=validate_restrictions(policy)
    if type(expected_revision) is not int or expected_revision<0:
        raise ValueError("Invalid policy revision")
    with con:
        _begin(con)
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        current=load_policy(con,owner,name)
        if current["revision"]!=expected_revision:
            raise ValueError("Stale policy revision")
        con.execute("UPDATE research_skill_policies SET policy_json=?,revision=revision+1,updated_at=CURRENT_TIMESTAMP WHERE owner_id=? AND skill_name=?",
                    (_canonical(policy),owner,name))
        _append_history(con,owner,name,expected_revision+1,policy,"updated")
        con.execute("UPDATE research_skill_installations SET enabled=0 WHERE owner_id=? AND skill_name=?",
                    (owner,name))
        return load_policy(con,owner,name)


def get_policy_history(con,owner,name):
    with read_snapshot(con):
        if not active_admin(con,owner):
            raise PermissionError("Administrator required")
        load_policy(con,owner,name)
        return [{"revision":rev,"policy":validate_restrictions(json.loads(raw)),
                 "event":event,"recorded_at":recorded}
                for rev,raw,event,recorded in con.execute(
                    "SELECT revision,policy_json,event,recorded_at FROM research_skill_policy_history WHERE owner_id=? AND skill_name=? ORDER BY revision DESC LIMIT 100",
                    (owner,name))]


def verify_policies(con):
    """Validate current and historical restrictions; allow pre-016 backup schemas."""
    with read_snapshot(con):
        tables={row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        versions={row[0] for row in con.execute("SELECT version FROM schema_migrations")} if "schema_migrations" in tables else set()
        has_history="research_skill_policy_history" in tables
        if not has_history and 16 in versions:
            raise ValueError("Missing skill policy history schema")
        if "research_skill_policies" not in tables:
            if 15 in versions or has_history:
                raise ValueError("Missing skill policy schema")
            return
        loader=load_policy if has_history else _load_current
        for owner,name in con.execute("SELECT owner_id,skill_name FROM research_skill_policies"):
            current=loader(con,owner,name)
            if not con.execute("SELECT 1 FROM research_skill_proposals WHERE owner_id=? AND skill_name=?",(owner,name)).fetchone():
                raise ValueError("Skill policy identity mismatch")
            if has_history:
                previous=None
                for revision,raw,event in con.execute(
                    "SELECT revision,policy_json,event FROM research_skill_policy_history WHERE owner_id=? AND skill_name=? ORDER BY revision",
                    (owner,name)):
                    if _canonical(validate_restrictions(json.loads(raw)))!=raw:
                        raise ValueError("Invalid historical policy")
                    if previous is None:
                        if event not in ("baseline","created") or (event=="created" and revision!=0):
                            raise ValueError("Invalid policy history origin")
                    elif revision!=previous+1 or event!="updated":
                        raise ValueError("Invalid policy history sequence")
                    previous=revision
                if previous!=current["revision"]:
                    raise ValueError("Skill policy history mismatch")
        if has_history and con.execute("SELECT 1 FROM research_skill_policy_history h LEFT JOIN research_skill_policies p ON p.owner_id=h.owner_id AND p.skill_name=h.skill_name WHERE p.owner_id IS NULL LIMIT 1").fetchone():
            raise ValueError("Orphaned policy history")
        if "research_skill_installations" in tables:
            for owner,name in con.execute("SELECT DISTINCT owner_id,skill_name FROM research_skill_installations"):
                loader(con,owner,name)

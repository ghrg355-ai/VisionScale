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


def load_policy(con,owner,name):
    row=con.execute("SELECT policy_json,revision FROM research_skill_policies WHERE owner_id=? AND skill_name=?",
                    (owner,name)).fetchone()
    if row is None:
        raise ValueError("Skill policy unavailable")
    raw,revision=row
    policy=validate_restrictions(json.loads(raw))
    if _canonical(policy)!=raw or type(revision) is not int or revision<0:
        raise ValueError("Invalid stored skill policy")
    return {"policy":policy,"revision":revision}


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
        con.execute("UPDATE research_skill_installations SET enabled=0 WHERE owner_id=? AND skill_name=?",
                    (owner,name))
        return load_policy(con,owner,name)


def verify_policies(con):
    """Legacy backups may predate this schema; validate all rows when present."""
    with read_snapshot(con):
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='research_skill_policies'").fetchone():
            if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_migrations'").fetchone() and con.execute("SELECT 1 FROM schema_migrations WHERE version=15").fetchone():
                raise ValueError("Missing skill policy schema")
            return
        for owner,name in con.execute("SELECT owner_id,skill_name FROM research_skill_policies"):
            load_policy(con,owner,name)
            if not con.execute("SELECT 1 FROM research_skill_proposals WHERE owner_id=? AND skill_name=?",(owner,name)).fetchone():
                raise ValueError("Skill policy identity mismatch")
        if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='research_skill_installations'").fetchone():
            for owner,name in con.execute("SELECT DISTINCT owner_id,skill_name FROM research_skill_installations"):
                load_policy(con,owner,name)

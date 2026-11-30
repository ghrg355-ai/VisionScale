"""Exercise the persistent policy service with migrated SQLite fixture data."""
import sqlite3
from pathlib import Path

import pytest

from database.migration_manager import migrate
from private_ai.learning import skill_policies as policies

ROOT = Path(__file__).resolve().parents[1] / "database/migrations"
LIMITED = {"operations": ["strip"], "max_input": 32, "max_output": 64}


@pytest.fixture
def policy_db(tmp_path):
    con = sqlite3.connect(tmp_path / "policy.sqlite")
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript("""
        CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY, role TEXT, disabled INTEGER);
        CREATE TABLE main_admin_identity(account_id INTEGER REFERENCES auth_accounts(id));
        CREATE TABLE conversations(id TEXT PRIMARY KEY,title TEXT,created_at TEXT,archived INTEGER DEFAULT 0);
        CREATE TABLE communications(request_id TEXT PRIMARY KEY,prompt TEXT,response TEXT,created_at TEXT,status TEXT);
        CREATE TABLE conversation_messages(conversation_id TEXT REFERENCES conversations(id),request_id TEXT UNIQUE REFERENCES communications(request_id));
        INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);
        INSERT INTO main_admin_identity VALUES(1);
    """)
    migrate(con, ROOT)
    # Relational fixture only: not evidence that the approval or artifact is valid.
    h = "a" * 64
    with con:
        con.execute("INSERT INTO research_drafts(id,owner_id,question,report_json,report_sha256) VALUES('d','1','Fixture','{}',?)", (h,))
        con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version) VALUES('p','1','strip','Fixture','d',?,'{}',?,1)", (h,h))
        con.execute("INSERT INTO research_skill_test_runs(id,owner_id,proposal_id,proposal_sha256,artifact_json,artifact_sha256,report_json,report_sha256,status) VALUES('t','1','p',?,'{}',?,'{}',?,'passed')", (h,h,h))
        rid = con.execute("INSERT INTO research_skill_reviews(owner_id,proposal_id,proposal_sha256,test_run_id,test_report_sha256,artifact_sha256,decision,review_note) VALUES('1','p',?,'t',?,?,'approved','Fixture')", (h,h,h)).lastrowid
        policies.ensure_policy_locked(con, "1", "strip")
        con.execute("INSERT INTO research_skill_installations(id,owner_id,proposal_id,review_id,skill_name,artifact_sha256,enabled) VALUES('i','1','p',?,'strip',?,1)", (rid,h))
    try:
        yield con
    finally:
        con.close()


def test_policy_update_disables_installation_and_records_history(policy_db):
    con = policy_db
    assert policies.get_policy(con, "1", "strip")["revision"] == 0
    assert policies.update_policy(con, "1", "strip", LIMITED, 0) == {"policy": LIMITED, "revision": 1}
    assert con.execute("SELECT enabled FROM research_skill_installations WHERE id='i'").fetchone() == (0,)
    assert [(e["revision"], e["event"]) for e in policies.get_policy_history(con, "1", "strip")] == [(1,"updated"),(0,"created")]
    policies.verify_policies(con)


@pytest.mark.parametrize("owner", ["2", "999"])
def test_non_admin_cannot_read_or_update(policy_db, owner):
    con = policy_db
    for operation in (lambda: policies.get_policy(con, owner, "strip"),
                      lambda: policies.get_policy_history(con, owner, "strip"),
                      lambda: policies.update_policy(con, owner, "strip", LIMITED, 0)):
        with pytest.raises(PermissionError):
            operation()
    assert policies.get_policy(con, "1", "strip")["revision"] == 0
    assert con.execute("SELECT enabled FROM research_skill_installations WHERE id='i'").fetchone() == (1,)


def test_stale_revision_rolls_back(policy_db):
    con = policy_db
    policies.update_policy(con, "1", "strip", LIMITED, 0)
    with pytest.raises(ValueError, match="Stale"):
        policies.update_policy(con, "1", "strip", dict(LIMITED, max_input=16), 0)
    assert policies.get_policy(con, "1", "strip") == {"policy": LIMITED, "revision": 1}
    assert not con.in_transaction
    policies.verify_policies(con)


def test_missing_policy_is_not_silently_recreated(policy_db):
    con = policy_db
    with con:
        con.execute("DELETE FROM research_skill_policies WHERE owner_id='1' AND skill_name='strip'")
    with pytest.raises(ValueError, match="unavailable"):
        with con:
            con.execute("BEGIN IMMEDIATE")
            policies.ensure_policy_locked(con, "1", "strip")
    assert con.execute("SELECT count(*) FROM research_skill_policies").fetchone() == (0,)
    with pytest.raises(ValueError):
        policies.verify_policies(con)


def test_corrupted_history_is_rejected(policy_db):
    con = policy_db
    policies.update_policy(con, "1", "strip", LIMITED, 0)
    with con:
        con.execute("DELETE FROM research_skill_policy_history WHERE revision=0")
    with pytest.raises(ValueError, match="history origin"):
        policies.verify_policies(con)


def test_out_of_scope_policy_rejected_without_changes(policy_db):
    con = policy_db
    with pytest.raises(ValueError):
        policies.update_policy(con, "1", "strip", dict(LIMITED, operations=["execute_shell"]), 0)
    assert policies.get_policy(con, "1", "strip")["revision"] == 0
    assert con.execute("SELECT enabled FROM research_skill_installations WHERE id='i'").fetchone() == (1,)

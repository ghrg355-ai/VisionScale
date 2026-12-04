import sqlite3
from pathlib import Path

import pytest
from private_ai.learning.master_competency import record_learning, learning_history


@pytest.fixture
def db():
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY, role TEXT, disabled INTEGER);
        CREATE TABLE main_admin_identity(account_id INTEGER PRIMARY KEY);
        INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'admin',0),(3,'user',0);
        INSERT INTO main_admin_identity VALUES(1);
    """)
    con.executescript((Path(__file__).resolve().parents[1] / "database/migrations/017_master_skill_learning.sql").read_text())
    yield con
    con.close()


def add(db, personality="male", skill="AI-452", day="2020-01-01", outcome="studied", digest="a"*64, owner="1"):
    return record_learning(db, owner, personality, skill, day=day, outcome=outcome, evidence_sha256=digest)


def test_independent_days_and_assessments(db):
    add(db)
    add(db, outcome="assessment_failed", digest="b"*64)
    add(db, day="2020-01-02", outcome="assessment_passed", digest="c"*64)
    add(db, personality="female", digest="d"*64)
    male = learning_history(db, "1", "male", "AI-452")
    female = learning_history(db, "1", "female", "AI-452")
    assert (male["study_days"], male["reported_passes"], male["reported_failures"]) == (2, 1, 1)
    assert (female["study_days"], female["reported_passes"], female["reported_failures"]) == (1, 0, 0)
    for history in (male, female):
        assert not history["evidence_verified"] and not history["mastery_verified"] and not history["execution_authorized"]
    assert learning_history(db, "1", "female", "AI-481")["records"] == []


def test_no_cross_personality_evidence_reuse(db):
    add(db)
    with pytest.raises(ValueError, match="already recorded"):
        add(db, personality="female")
    assert learning_history(db, "1", "female", "AI-452")["records"] == []


@pytest.mark.parametrize("owner", ["2", "3", "01", "missing", 1])
def test_non_owner_denied(db, owner):
    with pytest.raises(PermissionError):
        add(db, owner=owner)
    with pytest.raises(PermissionError):
        learning_history(db, owner, "male", "AI-452")


def test_disabled_admin_denied(db):
    add(db)
    with db:
        db.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
    with pytest.raises(PermissionError):
        learning_history(db, "1", "male", "AI-452")
    with pytest.raises(PermissionError):
        add(db, digest="e"*64)


@pytest.mark.parametrize("kwargs", [{"personality":"other"}, {"skill":"AI-000"}, {"skill":"AI-1001"}, {"skill":"AI-01"}, {"day":"2020-02-30"}, {"day":"9999-01-01"}, {"outcome":"mastered"}, {"digest":"X"*64}])
def test_invalid_records(db, kwargs):
    with pytest.raises(ValueError):
        add(db, **kwargs)
    assert db.execute("SELECT count(*) FROM master_skill_learning").fetchone()[0] == 0


def test_clean_transaction_and_read_snapshot(db):
    db.execute("BEGIN")
    with pytest.raises(ValueError, match="Clean transaction"):
        add(db)
    assert learning_history(db, "1", "male", "AI-452")["records"] == []
    assert db.in_transaction
    db.rollback()


def test_history_limit(db, monkeypatch):
    from private_ai.learning import master_competency
    monkeypatch.setattr(master_competency, "MAX_RECORDS", 1)
    add(db)
    with pytest.raises(ValueError, match="history limit"):
        add(db, digest="f"*64)
    assert len(learning_history(db, "1", "male", "AI-452")["records"]) == 1

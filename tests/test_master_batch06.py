import json
import sqlite3
from pathlib import Path

import pytest
from private_ai.learning.master_assessment import assessment_cases
from private_ai.learning.master_assessment_receipts import record_submitted_assessment
from private_ai.learning.master_competency import learning_history
from private_ai.learning.master_csv_skill import import_csv_records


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


def correct():
    return [json.dumps(c["expected"]) for c in assessment_cases("AI-455")]


def test_assessment_receipt_scoped(db):
    male = record_submitted_assessment(db, "1", "male", "AI-455", correct())
    female = record_submitted_assessment(db, "1", "female", "AI-455", ["[]", "[]"])
    assert male["receipt_sha256"] != female["receipt_sha256"]
    assert male["report"]["assessment_passed"] and not female["report"]["assessment_passed"]
    assert not male["full_report_persisted"] and not male["execution_authorized"]
    history = learning_history(db, "1", "male", "AI-455")
    assert history["reported_passes"] == 1 and not history["mastery_verified"]
    assert history["records"][0]["evidence_sha256"] == male["receipt_sha256"]
    assert learning_history(db, "1", "female", "AI-455")["reported_failures"] == 1


def test_replay_rejected(db):
    record_submitted_assessment(db, "1", "male", "AI-455", correct())
    with pytest.raises(ValueError, match="already recorded"):
        record_submitted_assessment(db, "1", "male", "AI-455", correct())
    assert db.execute("SELECT count(*) FROM master_skill_learning").fetchone()[0] == 1


@pytest.mark.parametrize("owner", ["2", "3", "missing"])
def test_unauthorized(db, owner):
    with pytest.raises(PermissionError):
        record_submitted_assessment(db, owner, "male", "AI-455", correct())
    assert db.execute("SELECT count(*) FROM master_skill_learning").fetchone()[0] == 0


def test_invalid_answer_no_record(db):
    with pytest.raises(ValueError):
        record_submitted_assessment(db, "1", "male", "AI-455", ["bad", "[]"])
    assert db.execute("SELECT count(*) FROM master_skill_learning").fetchone()[0] == 0


def test_csv_preserves_literal_values():
    assert import_csv_records('name,note\r\nবাংলা,"a,b"\r\nA,=1+1\r\n') == {
        "columns": ["name", "note"], "rows": [{"name": "বাংলা", "note": "a,b"}, {"name": "A", "note": "=1+1"}], "row_count": 2}


def test_csv_empty_data():
    assert import_csv_records("a,b\n")["rows"] == []


@pytest.mark.parametrize("source", [None, "", "a,a\n1,2", "a,\n1,2", "a,b\n1", 'a\n"unclosed', "a\n" + "x\n"*101, "a\n" + "x"*4097, "a\n\x00", "x"*65537])
def test_csv_rejects_invalid(source):
    with pytest.raises(ValueError):
        import_csv_records(source)

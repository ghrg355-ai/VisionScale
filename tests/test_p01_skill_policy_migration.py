"""Verify populated historical skill data survives policy schema upgrades."""
import hashlib
import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from database.migration_manager import migrate

ROOT = Path(__file__).resolve().parents[1] / "database/migrations"
DEFAULT_POLICY = {"max_input": 4096, "max_output": 16384,
                  "operations": ["casefold", "collapse_whitespace", "normalize_nfc", "strip"]}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


@pytest.mark.parametrize("boundary", [13, 14, 15])
def test_populated_skill_policy_upgrade(tmp_path, boundary):
    root = tmp_path / "migrations"
    root.mkdir()
    files = sorted(ROOT.glob("*.sql"))
    assert len(files) >= 16
    for path in files[:min(boundary, 14)]:
        shutil.copyfile(path, root / path.name)
    with closing(sqlite3.connect(tmp_path / "skills.db")) as con:
        con.execute("PRAGMA foreign_keys=ON")
        con.executescript("""
            CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY);
            CREATE TABLE conversations(id TEXT PRIMARY KEY,title TEXT,created_at TEXT,archived INTEGER DEFAULT 0);
            CREATE TABLE communications(request_id TEXT PRIMARY KEY,prompt TEXT,response TEXT,created_at TEXT,status TEXT);
            CREATE TABLE conversation_messages(conversation_id TEXT REFERENCES conversations(id),request_id TEXT UNIQUE REFERENCES communications(request_id));
        """)
        migrate(con, root)
        report = canonical({"fixture": "research"})
        spec = canonical({"fixture": "proposal"})
        artifact = canonical({"operations": ["strip"], "cases": [{"input": " a ", "expected": "a"}]})
        test_report = canonical({"fixture": "test report"})
        # Schema fixture only: not an application-approved executable skill.
        with con:
            con.execute("INSERT INTO research_drafts(id,owner_id,question,report_json,report_sha256) VALUES('d','1','Research',?,?)", (report, digest(report)))
            con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version) VALUES('p','1','strip','Normalize','d',?,?,?,1)", (digest(report), spec, digest(spec)))
            con.execute("INSERT INTO research_skill_test_runs(id,owner_id,proposal_id,proposal_sha256,artifact_json,artifact_sha256,report_json,report_sha256,status) VALUES('t','1','p',?,?,?,?,?,'passed')", (digest(spec), artifact, digest(artifact), test_report, digest(test_report)))
            review = con.execute("INSERT INTO research_skill_reviews(owner_id,proposal_id,proposal_sha256,test_run_id,test_report_sha256,artifact_sha256,decision,review_note) VALUES('1','p',?,'t',?,?,'approved','Fixture')", (digest(spec), digest(test_report), digest(artifact))).lastrowid
            con.execute("INSERT INTO research_skill_installations(id,owner_id,proposal_id,review_id,skill_name,artifact_sha256) VALUES('i','1','p',?,'strip',?)", (review, digest(artifact)))
        expected_policy = DEFAULT_POLICY
        expected_revision = 0
        if boundary == 15:
            shutil.copyfile(files[14], root / files[14].name)
            migrate(con, root)
            expected_policy = {"max_input": 32, "max_output": 64, "operations": ["strip"]}
            expected_revision = 3
            with con:
                con.execute("UPDATE research_skill_policies SET policy_json=?,revision=? WHERE owner_id='1' AND skill_name='strip'", (canonical(expected_policy), expected_revision))
        for path in files:
            shutil.copyfile(path, root / path.name)
        migrate(con, root)
        migrate(con, root)
        assert con.execute("SELECT policy_json,revision FROM research_skill_policies WHERE owner_id='1' AND skill_name='strip'").fetchone() == (canonical(expected_policy), expected_revision)
        assert con.execute("SELECT revision,policy_json,event FROM research_skill_policy_history WHERE owner_id='1' AND skill_name='strip'").fetchall() == [(expected_revision, canonical(expected_policy), "baseline")]
        assert con.execute("SELECT proposal_id,review_id,artifact_sha256,enabled FROM research_skill_installations WHERE id='i'").fetchone() == ("p", review, digest(artifact), 0)
        assert con.execute("PRAGMA foreign_key_check").fetchall() == []
        assert con.execute("PRAGMA integrity_check").fetchall() == [("ok",)]

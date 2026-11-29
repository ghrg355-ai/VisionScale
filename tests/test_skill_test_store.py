import json
import sqlite3
from pathlib import Path
from hashlib import sha256
import pytest
from private_ai.knowledge.research_store import save_draft,get_draft
from private_ai.learning.skill_proposals import generate_proposal,get_proposal
from private_ai.learning.skill_test_store import create_test_run,get_test_run

@pytest.fixture
def setup():
    con=sqlite3.connect(":memory:")
    con.execute("PRAGMA foreign_keys=ON")
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    for name in ("006_research_drafts.sql","007_research_knowledge.sql","010_skill_proposals.sql","011_skill_test_runs.sql"):
        con.executescript((root/name).read_text())
    con.executescript("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);"
                     "CREATE TABLE main_admin_identity(account_id INTEGER);"
                     "INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);"
                     "INSERT INTO main_admin_identity VALUES(1);")
    body="Whitespace normalization can remove leading and trailing spaces."
    did=save_draft(con,"1","Text normalization",[dict(reference=1,url="https://example.com/report",text=body,trusted=False,normalized_text_sha256=sha256(body.encode()).hexdigest())],[])
    report=get_draft(con,"1",did)["report"]
    spec=dict(summary="Strip text",requirements=["Text input"],implementation_steps=["Strip whitespace"],
              test_cases=["Compare output"],risks=["Input size"],candidate_ids=[report["claims"][0]["candidate"]["candidate_id"]])
    pid=generate_proposal(con,"1",did,report["report_sha256"],"strip","Normalize text",lambda _:json.dumps(spec))
    yield con,pid,get_proposal(con,"1",pid)["sha256"]
    con.close()

ARTIFACT={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}

def test_persistent_binding(setup):
    con,pid,digest=setup
    rid=create_test_run(con,"1",pid,digest,ARTIFACT)
    report=get_test_run(con,"1",rid)["report"]
    assert report["status"]=="passed"
    assert report["proposal_id"]==pid
    assert report["proposal_sha256"]==digest
    assert report["installation_allowed"] is False
    assert get_test_run(con,"2",rid) is None

def test_stale_and_unauthorized(setup):
    con,pid,digest=setup
    with pytest.raises(ValueError):
        create_test_run(con,"1",pid,"0"*64,ARTIFACT)
    with pytest.raises(PermissionError):
        create_test_run(con,"2",pid,digest,ARTIFACT)
    assert not con.execute("SELECT 1 FROM research_skill_test_runs").fetchone()

def test_report_tampering(setup):
    con,pid,digest=setup
    rid=create_test_run(con,"1",pid,digest,ARTIFACT)
    with con:
        con.execute("UPDATE research_skill_test_runs SET report_json='{}' WHERE id=?",(rid,))
    with pytest.raises(ValueError):
        get_test_run(con,"1",rid)

def test_failed_run_persisted(setup):
    con,pid,digest=setup
    rid=create_test_run(con,"1",pid,digest,{"operations":["strip"],"cases":[{"input":" a ","expected":"b"}]})
    assert get_test_run(con,"1",rid)["report"]["status"]=="failed"

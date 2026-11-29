import json
import sqlite3
from hashlib import sha256
from pathlib import Path
import pytest
from private_ai.knowledge.research_store import save_draft,get_draft
from private_ai.knowledge.reviewed_research import purge_old_drafts
from private_ai.learning.skill_proposals import generate_proposal,get_proposal

@pytest.fixture
def setup():
    con=sqlite3.connect(":memory:")
    con.execute("PRAGMA foreign_keys=ON")
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    for name in ("006_research_drafts.sql","007_research_knowledge.sql","010_skill_proposals.sql"):
        con.executescript((root/name).read_text())
    con.executescript("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);"
                     "CREATE TABLE main_admin_identity(account_id INTEGER);"
                     "INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);"
                     "INSERT INTO main_admin_identity VALUES(1);")
    body="A filter can be tested against a known input and expected output."
    did=save_draft(con,"1","Filter research",[dict(reference=1,url="https://example.com/report",text=body,trusted=False,normalized_text_sha256=sha256(body.encode()).hexdigest())],[])
    report=get_draft(con,"1",did)["report"]
    spec=dict(summary="Filter design",requirements=["Known input"],implementation_steps=["Design the filter"],
              test_cases=["Compare expected output"],risks=["Invalid input"],candidate_ids=[report["claims"][0]["candidate"]["candidate_id"]])
    yield con,did,report["report_sha256"],spec
    con.close()

def create(setup,spec=None,parent=None,owner="1"):
    con,did,digest,base=setup
    return generate_proposal(con,owner,did,digest,"filter","Improve filter",lambda _:json.dumps(base if spec is None else spec),parent)

def test_draft_and_scope(setup):
    con,*_=setup
    pid=create(setup)
    result=get_proposal(con,"1",pid)
    assert result["status"]=="draft"
    assert result["spec"]["execution_allowed"] is False
    assert result["spec"]["installation_allowed"] is False
    assert get_proposal(con,"2",pid) is None
    with pytest.raises(PermissionError):
        create(setup,owner="2")

def test_versions(setup):
    con,_,_,spec=setup
    first=create(setup)
    with pytest.raises(ValueError):
        create(setup,{**spec,"summary":"Updated design"})
    second=create(setup,{**spec,"summary":"Updated design"},first)
    assert get_proposal(con,"1",second)["version"]==2
    assert get_proposal(con,"1",second)["parent_id"]==first

@pytest.mark.parametrize("change",[{"candidate_ids":["fake"]},{"execution_allowed":True},{"test_cases":[]},{"summary":""}])
def test_invalid_model_output(setup,change):
    con,_,_,spec=setup
    with pytest.raises(ValueError):
        create(setup,{**spec,**change})
    assert not con.execute("SELECT 1 FROM research_skill_proposals").fetchone()

def test_stale_report(setup):
    con,did,_,spec=setup
    with pytest.raises(ValueError):
        generate_proposal(con,"1",did,"0"*64,"filter","Improve filter",lambda _:json.dumps(spec))

def test_tampered_proposal(setup):
    con,*_=setup
    pid=create(setup)
    with con:
        con.execute("UPDATE research_skill_proposals SET spec_json='{}' WHERE id=?",(pid,))
    with pytest.raises(ValueError):
        get_proposal(con,"1",pid)

def test_retention_preserves_source(setup):
    con,did,*_=setup
    create(setup)
    with con:
        con.execute("UPDATE research_drafts SET created_at='2000-01-01 00:00:00'")
    assert purge_old_drafts(con,"1",30)==0
    assert get_draft(con,"1",did) is not None


def test_historical_design_requires_rollback(setup):
    con,_,_,spec=setup
    first=create(setup)
    second=create(setup,{**spec,"summary":"Updated design"},first)
    with pytest.raises(ValueError):
        create(setup,spec,second)
    assert get_proposal(con,"1",second)["version"]==2

def test_metadata_binding(setup):
    con,*_=setup
    pid=create(setup)
    with con:
        con.execute("UPDATE research_skill_proposals SET objective='Different objective' WHERE id=?",(pid,))
    with pytest.raises(ValueError):
        get_proposal(con,"1",pid)

def test_revocation_during_generation(setup):
    con,did,digest,spec=setup
    def generate(_):
        with con:
            con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
        return json.dumps(spec)
    with pytest.raises(PermissionError):
        generate_proposal(con,"1",did,digest,"filter","Improve filter",generate)
    assert not con.execute("SELECT 1 FROM research_skill_proposals").fetchone()

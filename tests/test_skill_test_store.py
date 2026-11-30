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
    for name in ("006_research_drafts.sql","007_research_knowledge.sql","010_skill_proposals.sql","011_skill_test_runs.sql","012_skill_reviews.sql","013_skill_installations.sql","015_skill_restrictions.sql","016_skill_policy_history.sql"):
        con.executescript((root/name).read_text())
    con.executescript("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);"
                     "CREATE TABLE main_admin_identity(account_id INTEGER);"
                     "INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);"
                     "INSERT INTO main_admin_identity VALUES(1);"
                     "CREATE TABLE ai_control(id INTEGER PRIMARY KEY,paused INTEGER NOT NULL);"
                     "INSERT INTO ai_control VALUES(1,0);")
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


def approval_inputs(con,pid,digest):
    rid=create_test_run(con,"1",pid,digest,ARTIFACT)
    test=get_test_run(con,"1",rid)
    return dict(test_run_id=rid,test_report_sha256=test["report_sha256"],
                artifact_sha256=test["report"]["artifact_sha256"],acknowledge_scope=True)

def test_review_lifecycle(setup):
    from private_ai.learning.skill_review import review,history,current_approval
    con,pid,digest=setup
    data=approval_inputs(con,pid,digest)
    assert current_approval(con,"1",pid) is None
    rid=review(con,"1",pid,digest,"approved","Reviewed restricted text scope",**data)
    assert current_approval(con,"1",pid)["review_id"]==rid
    assert current_approval(con,"1",pid)["installed"] is False
    review(con,"1",pid,digest,"changes_requested","Need more cases")
    assert current_approval(con,"1",pid) is None
    review(con,"1",pid,digest,"approved","Reviewed again",**data)
    review(con,"1",pid,digest,"revoked","Withdrawn")
    assert current_approval(con,"1",pid) is None
    assert len(history(con,"1",pid))==4

def test_review_scope_and_stale_digest(setup):
    from private_ai.learning.skill_review import review
    con,pid,digest=setup
    data=approval_inputs(con,pid,digest)
    with pytest.raises(ValueError):
        review(con,"1",pid,digest,"approved","Review",**{**data,"acknowledge_scope":False})
    with pytest.raises(ValueError):
        review(con,"1",pid,digest,"approved","Review",**{**data,"artifact_sha256":"0"*64})
    with pytest.raises(PermissionError):
        review(con,"2",pid,digest,"approved","Review",**data)
    assert not con.execute("SELECT 1 FROM research_skill_reviews").fetchone()

def test_failed_tests_cannot_be_approved(setup):
    from private_ai.learning.skill_review import review
    con,pid,digest=setup
    rid=create_test_run(con,"1",pid,digest,{"operations":["strip"],"cases":[{"input":"a","expected":"b"}]})
    test=get_test_run(con,"1",rid)
    with pytest.raises(ValueError):
        review(con,"1",pid,digest,"approved","Review",test_run_id=rid,
               test_report_sha256=test["report_sha256"],artifact_sha256=test["report"]["artifact_sha256"],acknowledge_scope=True)

def test_approval_invalidated_by_tampering(setup):
    from private_ai.learning.skill_review import review,current_approval
    con,pid,digest=setup
    data=approval_inputs(con,pid,digest)
    review(con,"1",pid,digest,"approved","Review",**data)
    with con:
        con.execute("UPDATE research_skill_test_runs SET artifact_json='{}'")
    assert current_approval(con,"1",pid) is None


def test_installation_lifecycle(setup):
    from private_ai.learning.skill_review import review
    from private_ai.learning.skill_installation import install_skill,set_enabled,execute_skill,inventory
    con,pid,digest=setup
    with pytest.raises(ValueError):
        install_skill(con,"1",pid,1)
    rid=review(con,"1",pid,digest,"approved","Reviewed",**approval_inputs(con,pid,digest))
    iid=install_skill(con,"1",pid,rid)
    assert install_skill(con,"1",pid,rid)==iid
    assert inventory(con,"1")[0]["enabled"]==0
    with pytest.raises(ValueError):
        execute_skill(con,"1",iid," a ")
    set_enabled(con,"1",iid,True)
    assert execute_skill(con,"1",iid," a ")=="a"
    with pytest.raises(PermissionError):
        execute_skill(con,"2",iid," a ")
    set_enabled(con,"1",iid,False)
    with pytest.raises(ValueError):
        execute_skill(con,"1",iid," a ")

def test_revoked_installation_cannot_execute(setup):
    from private_ai.learning.skill_review import review
    from private_ai.learning.skill_installation import install_skill,set_enabled,execute_skill
    con,pid,digest=setup
    rid=review(con,"1",pid,digest,"approved","Reviewed",**approval_inputs(con,pid,digest))
    iid=install_skill(con,"1",pid,rid)
    set_enabled(con,"1",iid,True)
    review(con,"1",pid,digest,"revoked","Withdrawn")
    with pytest.raises(ValueError):
        execute_skill(con,"1",iid," a ")
    with pytest.raises(ValueError):
        set_enabled(con,"1",iid,True)
    set_enabled(con,"1",iid,False)


def test_rollback_fresh_version(setup):
    from private_ai.learning.skill_recovery import prepare_rollback,verify_skill_history
    from private_ai.learning.skill_review import current_approval
    con,pid,digest=setup
    p=get_proposal(con,"1",pid)["spec"]
    second=generate_proposal(con,"1",p["draft_id"],p["report_sha256"],p["skill_name"],
                             "Updated objective",lambda _:json.dumps(p["design"]),pid)
    third=prepare_rollback(con,"1",pid,digest,second,"Restore prior design")
    restored=get_proposal(con,"1",third)
    assert restored["version"]==3 and restored["parent_id"]==second
    assert restored["spec"]["design"]==p["design"]
    assert restored["spec"]["rollback"]["source_proposal_id"]==pid
    assert current_approval(con,"1",third) is None
    verify_skill_history(con)
    with pytest.raises(ValueError):
        prepare_rollback(con,"1",pid,digest,second,"Stale latest")

def test_history_rejects_corrupt_artifact(setup):
    from private_ai.learning.skill_recovery import verify_skill_history
    con,pid,digest=setup
    create_test_run(con,"1",pid,digest,ARTIFACT)
    verify_skill_history(con)
    with con:
        con.execute("UPDATE research_skill_test_runs SET artifact_json='{}'")
    with pytest.raises(ValueError):
        verify_skill_history(con)


def test_paused_ai_cannot_execute(setup):
    from private_ai.learning.skill_review import review
    from private_ai.learning.skill_installation import install_skill,set_enabled,execute_skill,SkillPaused
    con,pid,digest=setup
    rid=review(con,"1",pid,digest,"approved","Reviewed",**approval_inputs(con,pid,digest))
    iid=install_skill(con,"1",pid,rid)
    set_enabled(con,"1",iid,True)
    with con:
        con.execute("UPDATE ai_control SET paused=1 WHERE id=1")
    with pytest.raises(SkillPaused):
        execute_skill(con,"1",iid," a ")
    with con:
        con.execute("UPDATE ai_control SET paused=0 WHERE id=1")
    assert execute_skill(con,"1",iid," a ")=="a"

def test_review_disables_prior_installation(setup):
    from private_ai.learning.skill_review import review
    from private_ai.learning.skill_installation import install_skill,set_enabled,inventory
    con,pid,digest=setup
    data=approval_inputs(con,pid,digest)
    first=review(con,"1",pid,digest,"approved","Reviewed",**data)
    iid=install_skill(con,"1",pid,first)
    set_enabled(con,"1",iid,True)
    review(con,"1",pid,digest,"approved","Re-reviewed",**data)
    assert inventory(con,"1")[0]["enabled"]==0

def test_rehashed_false_report_rejected(setup):
    from private_ai.knowledge.research_store import _canonical,_digest
    con,pid,digest=setup
    rid=create_test_run(con,"1",pid,digest,{"operations":["strip"],"cases":[{"input":" a ","expected":"wrong"}]})
    report=get_test_run(con,"1",rid)["report"]
    report["status"]="passed"
    report["functional_cases"][0]["passed"]=True
    raw=_canonical(report)
    with con:
        con.execute("UPDATE research_skill_test_runs SET report_json=?,report_sha256=?,status='passed' WHERE id=?",(raw,_digest(raw),rid))
    with pytest.raises(ValueError):
        get_test_run(con,"1",rid)

"""Seeded research fixture; exercise real persistence, review and installation services."""
import sqlite3
from pathlib import Path
import pytest
from private_ai.knowledge.research_store import _canonical,_digest
from private_ai.learning import skill_test_store as store
from private_ai.learning.skill_review import review,current_approval
from private_ai.learning.skill_installation import install_skill,set_enabled,execute_skill,inventory,SkillPaused

ARTIFACT={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}

@pytest.fixture
def seeded(monkeypatch):
    con=sqlite3.connect(":memory:")
    con.execute("PRAGMA foreign_keys=ON")
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    for n in (6,10,11,12,13,15,16):
        con.executescript(next(root.glob(f"{n:03d}_*.sql")).read_text())
    con.executescript("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);"
                     "CREATE TABLE main_admin_identity(account_id INTEGER);"
                     "INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);"
                     "INSERT INTO main_admin_identity VALUES(1);"
                     "CREATE TABLE ai_control(id INTEGER PRIMARY KEY,paused INTEGER NOT NULL);"
                     "INSERT INTO ai_control VALUES(1,0);")
    digest="a"*64
    spec={"skill_name":"strip","objective":"Normalize text","draft_id":"d","report_sha256":digest,"execution_allowed":False,"installation_allowed":False,"approval_required":True}
    raw=_canonical(spec)
    pd=_digest(raw)
    with con:
        con.execute("INSERT INTO research_drafts(id,owner_id,question,report_json,report_sha256) VALUES('d','1','Seeded research','{}',?)",(digest,))
        con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version) VALUES('p','1','strip','Normalize text','d',?,?,?,1)",(digest,raw,pd))
    def evidence(db,owner,did):
        row=db.execute("SELECT status,report_sha256 FROM research_drafts WHERE owner_id=? AND id=?",(owner,did)).fetchone()
        return {"draft":{"status":row[0],"report":{"report_sha256":row[1]}}} if row else None
    monkeypatch.setattr(store,"evidence_snapshot",evidence)
    try:
        yield con,pd
    finally:
        con.close()

def inputs(con,pd,artifact=ARTIFACT):
    rid=store.create_test_run(con,"1","p",pd,artifact)
    t=store.get_test_run(con,"1",rid)
    return dict(test_run_id=rid,test_report_sha256=t["report_sha256"],artifact_sha256=t["report"]["artifact_sha256"],acknowledge_scope=True)

def activate(con,pd):
    data=inputs(con,pd)
    rid=review(con,"1","p",pd,"approved","Reviewed",**data)
    iid=install_skill(con,"1","p",rid)
    assert install_skill(con,"1","p",rid)==iid
    assert inventory(con,"1")[0]["enabled"]==0
    with pytest.raises(ValueError):
        execute_skill(con,"1",iid," a ")
    set_enabled(con,"1",iid,True)
    return iid,data

def test_lifecycle(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    assert execute_skill(con,"1",iid," a ")=="a"
    set_enabled(con,"1",iid,False)
    with pytest.raises(ValueError):
        execute_skill(con,"1",iid," a ")

def test_revocation(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    review(con,"1","p",pd,"revoked","Withdrawn")
    assert current_approval(con,"1","p") is None
    assert inventory(con,"1")[0]["enabled"]==0
    with pytest.raises(ValueError):
        set_enabled(con,"1",iid,True)

def test_new_review_disables_old_installation(seeded):
    con,pd=seeded
    iid,data=activate(con,pd)
    review(con,"1","p",pd,"approved","Re-reviewed",**data)
    assert inventory(con,"1")[0]["enabled"]==0
    with pytest.raises(ValueError):
        set_enabled(con,"1",iid,True)

def test_pause(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    with con:
        con.execute("UPDATE ai_control SET paused=1")
    with pytest.raises(SkillPaused):
        execute_skill(con,"1",iid," a ")
    with con:
        con.execute("UPDATE ai_control SET paused=0")
    assert execute_skill(con,"1",iid," a ")=="a"

def test_unauthorized(seeded):
    con,pd=seeded
    iid,data=activate(con,pd)
    assert store.get_test_run(con,"2",data["test_run_id"]) is None
    with pytest.raises(PermissionError):
        execute_skill(con,"2",iid," a ")
    with pytest.raises(PermissionError):
        review(con,"2","p",pd,"approved","Reviewed",**data)

def test_rehashed_report(seeded):
    con,pd=seeded
    data=inputs(con,pd,{"operations":["strip"],"cases":[{"input":" a ","expected":"wrong"}]})
    rid=data["test_run_id"]
    r=store.get_test_run(con,"1",rid)["report"]
    r["status"]="passed"
    r["functional_cases"][0]["passed"]=True
    raw=_canonical(r)
    with con:
        con.execute("UPDATE research_skill_test_runs SET report_json=?,report_sha256=?,status='passed' WHERE id=?",(raw,_digest(raw),rid))
    with pytest.raises(ValueError):
        store.get_test_run(con,"1",rid)
    with pytest.raises(ValueError):
        review(con,"1","p",pd,"approved","Reviewed",**{**data,"test_report_sha256":_digest(raw)})

def test_no_approval_no_install(seeded):
    con,pd=seeded
    with pytest.raises(ValueError):
        install_skill(con,"1","p",1)

def test_failed_report_rejects_approval(seeded):
    con,pd=seeded
    data=inputs(con,pd,{"operations":["strip"],"cases":[{"input":" a ","expected":"wrong"}]})
    with pytest.raises(ValueError):
        review(con,"1","p",pd,"approved","Reviewed",**data)


def test_history_and_rollback(seeded,monkeypatch):
    from private_ai.learning import skill_recovery as recovery
    from private_ai.learning.skill_proposals import get_proposal
    import json
    con,pd=seeded
    monkeypatch.setattr(recovery,'evidence_snapshot',store.evidence_snapshot)
    iid,_=activate(con,pd)
    old=get_proposal(con,'1','p')['spec']
    raw=_canonical(dict(old,objective='Updated objective'))
    with con:
        con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version,parent_id) VALUES('p2','1','strip','Updated objective','d',?,?,?,2,'p')",('a'*64,raw,_digest(raw)))
    pid=recovery.prepare_rollback(con,'1','p',pd,'p2','Restore earlier design')
    assert get_proposal(con,'1',pid)['version']==3
    assert current_approval(con,'1',pid) is None
    assert inventory(con,'1')[0]['enabled']==0
    recovery.verify_skill_history(con)
    spec=get_proposal(con,'1',pid)['spec']
    spec['rollback']['source_sha256']='0'*64
    raw=_canonical(spec)
    with con:
        con.execute('UPDATE research_skill_proposals SET spec_json=?,spec_sha256=? WHERE id=?',(raw,_digest(raw),pid))
    with pytest.raises(ValueError,match='Rollback provenance mismatch'):
        recovery.verify_skill_history(con)


def test_partial_skill_schema(seeded,monkeypatch):
    from private_ai.learning import skill_recovery as recovery
    con,pd=seeded
    monkeypatch.setattr(recovery,'evidence_snapshot',store.evidence_snapshot)
    rid=store.create_test_run(con,'1','p',pd,ARTIFACT)
    with con:
        con.execute('DROP TABLE research_skill_installations')
        con.execute('DROP TABLE research_skill_reviews')
    recovery.verify_skill_history(con)
    with con:
        con.execute("UPDATE research_skill_test_runs SET artifact_json='{}' WHERE id=?",(rid,))
    with pytest.raises(ValueError,match='integrity failure'):
        recovery.verify_skill_history(con)


def test_inventory_fails_closed_for_tampered_installation(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    with con:
        con.execute("UPDATE research_skill_installations SET skill_name='wrong' WHERE id=?",(iid,))
    assert inventory(con,"1")[0]["enabled"]==0
    with pytest.raises(ValueError,match="skill name mismatch"):
        execute_skill(con,"1",iid," a ")
    with pytest.raises(ValueError,match="skill name mismatch"):
        set_enabled(con,"1",iid,True)


def test_inventory_fails_closed_for_superseded_proposal(seeded):
    from private_ai.learning.skill_proposals import get_proposal
    con,pd=seeded
    iid,_=activate(con,pd)
    spec=get_proposal(con,"1","p")["spec"]
    raw=_canonical(dict(spec,objective="Updated objective"))
    with con:
        con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version,parent_id) VALUES('p2','1','strip','Updated objective','d',?,?,?,2,'p')",('a'*64,raw,_digest(raw)))
    assert inventory(con,"1")[0]["enabled"]==0
    with pytest.raises(ValueError):
        execute_skill(con,"1",iid," a ")


def test_skill_inventory_snapshot_during_revocation(seeded,tmp_path,monkeypatch):
    from private_ai.learning import skill_installation as installation
    con,pd=seeded
    iid,_=activate(con,pd)
    filename=tmp_path/"skill-snapshot.sqlite"
    reader=sqlite3.connect(filename)
    writer=sqlite3.connect(filename)
    try:
        con.backup(reader)
        reader.execute("PRAGMA journal_mode=WAL")
        writer.execute("PRAGMA foreign_keys=ON")
        original=installation._artifact
        def revoke_before_artifact(db,owner,*args):
            review(writer,"1","p",pd,"revoked","Concurrent withdrawal")
            return original(db,owner,*args)
        monkeypatch.setattr(installation,"_artifact",revoke_before_artifact)
        assert inventory(reader,"1")[0]["enabled"]==1
        assert not reader.in_transaction
        monkeypatch.setattr(installation,"_artifact",original)
        assert inventory(reader,"1")[0]["enabled"]==0
        assert not reader.in_transaction
    finally:
        reader.close()
        writer.close()


def test_approval_snapshot_preserves_caller_transaction(seeded):
    con,pd=seeded
    activate(con,pd)
    con.execute("BEGIN")
    con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
    with pytest.raises(PermissionError):
        current_approval(con,"1","p")
    assert con.in_transaction
    con.rollback()
    assert current_approval(con,"1","p") is not None
    assert not con.in_transaction


def test_model_correction_requires_fresh_review(seeded):
    import json
    con,pd=seeded
    original={"operations":["casefold"],"cases":[{"input":" A ","expected":"a"}]}
    rid=store.create_test_run(con,"1","p",pd,original)
    digest=store.get_test_run(con,"1",rid)["report_sha256"]
    candidate=dict(original,operations=["strip","casefold"])
    new=store.create_corrected_test(con,"1","p",pd,rid,digest,lambda _:json.dumps(candidate))
    assert new!=rid
    assert store.get_test_run(con,"1",new)["report"]["status"]=="passed"
    assert current_approval(con,"1","p") is None
    assert inventory(con,"1")==[]
    with pytest.raises(ValueError):
        store.create_corrected_test(con,"1","p",pd,rid,digest,lambda _:json.dumps(dict(candidate,cases=[{"input":"a","expected":"a"}])))
    with pytest.raises(PermissionError):
        store.create_corrected_test(con,"2","p",pd,rid,digest,lambda _:pytest.fail("Unauthorized model call"))


def test_correction_rechecks_pause_after_model(seeded):
    import json
    con,pd=seeded
    original={"operations":["casefold"],"cases":[{"input":" A ","expected":"a"}]}
    rid=store.create_test_run(con,"1","p",pd,original)
    digest=store.get_test_run(con,"1",rid)["report_sha256"]
    def generate(_):
        with con:
            con.execute("UPDATE ai_control SET paused=1")
        return json.dumps(dict(original,operations=["strip","casefold"]))
    with pytest.raises(store.CorrectionPaused):
        store.create_corrected_test(con,"1","p",pd,rid,digest,generate)
    assert con.execute("SELECT count(*) FROM research_skill_test_runs").fetchone()[0]==1


@pytest.mark.parametrize("change",["disabled","superseded"])
def test_correction_rechecks_authority_and_version_after_model(seeded,change):
    import json
    from private_ai.learning.skill_proposals import get_proposal
    con,pd=seeded
    original={"operations":["casefold"],"cases":[{"input":" A ","expected":"a"}]}
    rid=store.create_test_run(con,"1","p",pd,original)
    digest=store.get_test_run(con,"1",rid)["report_sha256"]
    def generate(_):
        with con:
            if change=="disabled":
                con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
            else:
                spec=get_proposal(con,"1","p")["spec"]
                raw=_canonical(dict(spec,objective="Updated objective"))
                con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version,parent_id) VALUES('p2','1','strip','Updated objective','d',?,?,?,2,'p')",("a"*64,raw,_digest(raw)))
        return json.dumps(dict(original,operations=["strip","casefold"]))
    with pytest.raises(PermissionError if change=="disabled" else ValueError):
        store.create_corrected_test(con,"1","p",pd,rid,digest,generate)
    assert con.execute("SELECT count(*) FROM research_skill_test_runs").fetchone()[0]==1


@pytest.fixture
def correction_lineage(seeded):
    import json
    con,pd=seeded
    original={"operations":["casefold"],"cases":[{"input":" A ","expected":"a"}]}
    rid=store.create_test_run(con,"1","p",pd,original)
    digest=store.get_test_run(con,"1",rid)["report_sha256"]
    new=store.create_corrected_test(con,"1","p",pd,rid,digest,
        lambda _:json.dumps(dict(original,operations=["strip","casefold"])))
    return con,pd,original,rid,digest,new


def test_correction_lineage_and_missing_parent(correction_lineage):
    con,_,_,rid,digest,new=correction_lineage
    result=store.get_test_run(con,"1",new)
    assert result["correction_depth"]==1
    assert result["report"]["correction_source"]=={"test_run_id":rid,"report_sha256":digest}
    assert store.get_test_run(con,"1",rid)["correction_depth"]==0
    with con:
        con.execute("DELETE FROM research_skill_test_runs WHERE id=?",(rid,))
    with pytest.raises(ValueError,match="parent unavailable"):
        store.get_test_run(con,"1",new)


@pytest.mark.parametrize("cycle",[False,True])
def test_correction_rejects_rehashed_lineage(correction_lineage,cycle):
    con,_,_,_,_,new=correction_lineage
    report=store.get_test_run(con,"1",new)["report"]
    if cycle:
        report["correction_source"]["test_run_id"]=new
    else:
        report["correction_source"]["report_sha256"]="0"*64
    raw=_canonical(report)
    with con:
        con.execute("UPDATE research_skill_test_runs SET report_json=?,report_sha256=? WHERE id=?",(raw,_digest(raw),new))
    with pytest.raises(ValueError,match="Invalid correction lineage" if cycle else "parent binding mismatch"):
        store.get_test_run(con,"1",new)


def test_correction_depth_is_bounded(seeded):
    import json
    con,pd=seeded
    original={"operations":["casefold"],"cases":[{"input":" A ","expected":"a"}]}
    rid=store.create_test_run(con,"1","p",pd,original)
    digest=store.get_test_run(con,"1",rid)["report_sha256"]
    for depth in range(1,store.MAX_CORRECTION_DEPTH+1):
        rid=store.create_corrected_test(con,"1","p",pd,rid,digest,lambda _:json.dumps(original))
        result=store.get_test_run(con,"1",rid)
        assert result["correction_depth"]==depth
        digest=result["report_sha256"]
    with pytest.raises(ValueError,match="history limit"):
        store.create_corrected_test(con,"1","p",pd,rid,digest,lambda _:pytest.fail("Unexpected model call"))
    assert con.execute("SELECT count(*) FROM research_skill_test_runs").fetchone()[0]==store.MAX_CORRECTION_DEPTH+1


def test_recovery_rejects_corrupt_correction_history(correction_lineage,monkeypatch):
    from private_ai.learning import skill_recovery as recovery
    con,_,_,rid,_,_=correction_lineage
    monkeypatch.setattr(recovery,"evidence_snapshot",store.evidence_snapshot)
    recovery.verify_skill_history(con)
    with con:
        con.execute("DELETE FROM research_skill_test_runs WHERE id=?",(rid,))
    with pytest.raises(ValueError,match="parent unavailable"):
        recovery.verify_skill_history(con)


def test_installation_pause_and_emergency_disable(seeded):
    con,pd=seeded
    data=inputs(con,pd)
    rid=review(con,"1","p",pd,"approved","Reviewed",**data)
    with con:
        con.execute("UPDATE ai_control SET paused=1")
    with pytest.raises(SkillPaused):
        install_skill(con,"1","p",rid)
    with con:
        con.execute("UPDATE ai_control SET paused=0")
    iid=install_skill(con,"1","p",rid)
    set_enabled(con,"1",iid,True)
    with con:
        con.execute("UPDATE ai_control SET paused=1")
    set_enabled(con,"1",iid,False)
    with pytest.raises(SkillPaused):
        set_enabled(con,"1",iid,True)
    assert inventory(con,"1")[0]["enabled"]==0


def test_reinstall_rejects_corrupt_existing_binding(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    rid=current_approval(con,"1","p")["review_id"]
    with con:
        con.execute("UPDATE research_skill_installations SET skill_name='incorrect' WHERE id=?",(iid,))
    with pytest.raises(ValueError,match="Existing installation binding mismatch"):
        install_skill(con,"1","p",rid)


def test_execution_denies_unknown_scope(seeded,monkeypatch):
    from private_ai.learning import skill_installation as installation
    con,pd=seeded
    iid,_=activate(con,pd)
    original=installation.current_approval
    monkeypatch.setattr(installation,"current_approval",
                        lambda *args:dict(original(*args),scope="arbitrary_code"))
    with pytest.raises(ValueError,match="Unsupported approval capability scope"):
        execute_skill(con,"1",iid," a ")
    assert inventory(con,"1")[0]["enabled"]==0


def test_rollback_disables_old_and_requires_new_test_and_review(seeded,monkeypatch):
    from private_ai.learning import skill_recovery as recovery
    from private_ai.learning.skill_proposals import get_proposal
    con,pd=seeded
    monkeypatch.setattr(recovery,"evidence_snapshot",store.evidence_snapshot)
    old_iid,_=activate(con,pd)
    old_rid=current_approval(con,"1","p")["review_id"]
    raw=_canonical(dict(get_proposal(con,"1","p")["spec"],objective="Updated objective"))
    with con:
        con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version,parent_id) VALUES('p2','1','strip','Updated objective','d',?,?,?,2,'p')",("a"*64,raw,_digest(raw)))
    new_pid=recovery.prepare_rollback(con,"1","p",pd,"p2","Restore approved design")
    new_digest=get_proposal(con,"1",new_pid)["sha256"]
    with pytest.raises(ValueError):
        execute_skill(con,"1",old_iid," a ")
    with pytest.raises(ValueError):
        install_skill(con,"1",new_pid,old_rid)
    tid=store.create_test_run(con,"1",new_pid,new_digest,ARTIFACT)
    t=store.get_test_run(con,"1",tid)
    rid=review(con,"1",new_pid,new_digest,"approved","Fresh review",test_run_id=tid,
               test_report_sha256=t["report_sha256"],artifact_sha256=t["report"]["artifact_sha256"],
               acknowledge_scope=True)
    iid=install_skill(con,"1",new_pid,rid)
    assert iid!=old_iid
    set_enabled(con,"1",iid,True)
    assert execute_skill(con,"1",iid," a ")=="a"
    recovery.verify_skill_history(con)


def test_disabled_admin_cannot_manage_or_execute(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    rid=current_approval(con,"1","p")["review_id"]
    with con:
        con.execute("UPDATE auth_accounts SET disabled=1 WHERE id=1")
    for action in (lambda:install_skill(con,"1","p",rid),
                   lambda:set_enabled(con,"1",iid,True),
                   lambda:execute_skill(con,"1",iid," a "),
                   lambda:inventory(con,"1")):
        with pytest.raises(PermissionError):
            action()


def test_missing_pause_control_denies_execution_and_activation(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    with con:
        con.execute("DELETE FROM ai_control")
    with pytest.raises(SkillPaused):
        execute_skill(con,"1",iid," a ")
    set_enabled(con,"1",iid,False)
    with pytest.raises(SkillPaused):
        set_enabled(con,"1",iid,True)


def test_revoked_review_cannot_reinstall(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    rid=current_approval(con,"1","p")["review_id"]
    review(con,"1","p",pd,"revoked","Withdrawn")
    with pytest.raises(ValueError):
        install_skill(con,"1","p",rid)
    with pytest.raises(ValueError):
        execute_skill(con,"1",iid," a ")


def test_recovery_rejects_tampered_installation(seeded,monkeypatch):
    from private_ai.learning import skill_recovery as recovery
    con,pd=seeded
    monkeypatch.setattr(recovery,"evidence_snapshot",store.evidence_snapshot)
    iid,_=activate(con,pd)
    recovery.verify_skill_history(con)
    with con:
        con.execute("UPDATE research_skill_installations SET artifact_sha256=? WHERE id=?",("0"*64,iid))
    with pytest.raises(ValueError,match="Installation binding mismatch"):
        recovery.verify_skill_history(con)


def test_policy_enforcement_and_revision(seeded):
    from private_ai.learning.skill_policies import get_policy,update_policy
    con,pd=seeded
    iid,_=activate(con,pd)
    assert get_policy(con,"1","strip")["revision"]==0
    policy={"operations":["strip"],"max_input":10,"max_output":2}
    assert update_policy(con,"1","strip",policy,0)["revision"]==1
    assert inventory(con,"1")[0]["enabled"]==0
    with pytest.raises(ValueError,match="Stale policy"):
        update_policy(con,"1","strip",policy,0)
    set_enabled(con,"1",iid,True)
    assert execute_skill(con,"1",iid," a ")=="a"
    with pytest.raises(ValueError,match="Policy input"):
        execute_skill(con,"1",iid,"a"*11)
    with pytest.raises(ValueError,match="Policy output"):
        execute_skill(con,"1",iid,"abc")
    update_policy(con,"1","strip",dict(policy,operations=["casefold"]),1)
    with pytest.raises(ValueError,match="Operation denied"):
        set_enabled(con,"1",iid,True)


def test_missing_policy_fails_closed(seeded):
    con,pd=seeded
    iid,_=activate(con,pd)
    rid=current_approval(con,"1","p")["review_id"]
    with con:
        con.execute("DELETE FROM research_skill_policies")
    assert inventory(con,"1")[0]["enabled"]==0
    for action in (lambda:execute_skill(con,"1",iid," a "),
                   lambda:set_enabled(con,"1",iid,True),
                   lambda:install_skill(con,"1","p",rid)):
        with pytest.raises(ValueError,match="Skill policy unavailable"):
            action()


def test_policy_admin_and_recovery(seeded,monkeypatch):
    from private_ai.learning.skill_policies import get_policy,update_policy
    from private_ai.learning import skill_recovery as recovery
    con,pd=seeded
    activate(con,pd)
    monkeypatch.setattr(recovery,"evidence_snapshot",store.evidence_snapshot)
    policy={"operations":["strip"],"max_input":10,"max_output":2}
    with pytest.raises(PermissionError):
        get_policy(con,"2","strip")
    with pytest.raises(PermissionError):
        update_policy(con,"2","strip",policy,0)
    with pytest.raises(ValueError):
        update_policy(con,"1","strip",dict(policy,network=True),0)
    recovery.verify_skill_history(con)
    with con:
        con.execute("UPDATE research_skill_policies SET policy_json='{}'")
    with pytest.raises(ValueError,match="Invalid restriction policy"):
        recovery.verify_skill_history(con)


def test_policy_migration_backfills_existing_installation(seeded):
    from private_ai.learning.skill_policies import get_policy
    con,pd=seeded
    iid,_=activate(con,pd)
    with con:
        con.execute("DROP TABLE research_skill_policy_history")
        con.execute("DROP TABLE research_skill_policies")
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    con.executescript((root/"015_skill_restrictions.sql").read_text())
    con.executescript((root/"016_skill_policy_history.sql").read_text())
    assert get_policy(con,"1","strip")["revision"]==0
    assert execute_skill(con,"1",iid," a ")=="a"
    assert con.execute("PRAGMA foreign_key_check").fetchall()==[]


def test_policy_persists_through_fresh_rollback(seeded,monkeypatch):
    from private_ai.learning.skill_policies import get_policy,update_policy
    from private_ai.learning import skill_recovery as recovery
    from private_ai.learning.skill_proposals import get_proposal
    con,pd=seeded
    monkeypatch.setattr(recovery,"evidence_snapshot",store.evidence_snapshot)
    activate(con,pd)
    policy={"operations":["strip"],"max_input":10,"max_output":2}
    update_policy(con,"1","strip",policy,0)
    raw=_canonical(dict(get_proposal(con,"1","p")["spec"],objective="Updated objective"))
    with con:
        con.execute("INSERT INTO research_skill_proposals(id,owner_id,skill_name,objective,draft_id,report_sha256,spec_json,spec_sha256,version,parent_id) VALUES('p2','1','strip','Updated objective','d',?,?,?,2,'p')",("a"*64,raw,_digest(raw)))
    new=recovery.prepare_rollback(con,"1","p",pd,"p2","Restore design")
    digest=get_proposal(con,"1",new)["sha256"]
    tid=store.create_test_run(con,"1",new,digest,ARTIFACT)
    report=store.get_test_run(con,"1",tid)
    rid=review(con,"1",new,digest,"approved","Fresh review",test_run_id=tid,
               test_report_sha256=report["report_sha256"],artifact_sha256=report["report"]["artifact_sha256"],
               acknowledge_scope=True)
    iid=install_skill(con,"1",new,rid)
    assert get_policy(con,"1","strip")=={"policy":policy,"revision":1}
    set_enabled(con,"1",iid,True)
    with pytest.raises(ValueError,match="Policy output"):
        execute_skill(con,"1",iid,"abc")
    assert execute_skill(con,"1",iid," a ")=="a"


def test_policy_history_lifecycle_and_tamper(seeded,monkeypatch):
    from private_ai.learning.skill_policies import get_policy_history,update_policy
    from private_ai.learning import skill_recovery as recovery
    con,pd=seeded
    iid,_=activate(con,pd)
    policy={"operations":["strip"],"max_input":10,"max_output":2}
    update_policy(con,"1","strip",policy,0)
    update_policy(con,"1","strip",dict(policy,max_output=3),1)
    entries=get_policy_history(con,"1","strip")
    assert [e["revision"] for e in entries]==[2,1,0]
    assert [e["event"] for e in entries]==["updated","updated","created"]
    assert entries[1]["policy"]==policy
    with pytest.raises(PermissionError):
        get_policy_history(con,"2","strip")
    monkeypatch.setattr(recovery,"evidence_snapshot",store.evidence_snapshot)
    recovery.verify_skill_history(con)
    with con:
        con.execute("DELETE FROM research_skill_policy_history WHERE revision=1")
    with pytest.raises(ValueError,match="history sequence"):
        recovery.verify_skill_history(con)
    with con:
        con.execute("DELETE FROM research_skill_policy_history WHERE revision=2")
    with pytest.raises(ValueError,match="history mismatch"):
        set_enabled(con,"1",iid,True)


def test_policy_history_migration_preserves_current_revision(seeded,monkeypatch):
    from private_ai.learning.skill_policies import get_policy_history,update_policy
    from private_ai.learning import skill_recovery as recovery
    con,pd=seeded
    activate(con,pd)
    policy={"operations":["strip"],"max_input":10,"max_output":2}
    update_policy(con,"1","strip",policy,0)
    with con:
        con.execute("DROP TABLE research_skill_policy_history")
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    con.executescript((root/"016_skill_policy_history.sql").read_text())
    history=get_policy_history(con,"1","strip")
    assert len(history)==1 and history[0]["revision"]==1 and history[0]["event"]=="baseline"
    assert history[0]["policy"]==policy
    update_policy(con,"1","strip",dict(policy,max_output=3),1)
    monkeypatch.setattr(recovery,"evidence_snapshot",store.evidence_snapshot)
    recovery.verify_skill_history(con)


def test_offline_restore_preserves_policy_but_revokes_execution(seeded,tmp_path,monkeypatch):
    from database.recovery import copy_database
    from private_ai.knowledge import reviewed_research
    from private_ai.learning import skill_recovery
    from private_ai.learning.skill_policies import get_policy_history,update_policy
    con,pd=seeded
    iid,_=activate(con,pd)
    policy={"operations":["strip"],"max_input":10,"max_output":2}
    update_policy(con,"1","strip",policy,0)
    set_enabled(con,"1",iid,True)
    history=get_policy_history(con,"1","strip")
    monkeypatch.setattr(reviewed_research,"evidence_snapshot",store.evidence_snapshot)
    monkeypatch.setattr(skill_recovery,"evidence_snapshot",store.evidence_snapshot)
    con.executescript("CREATE TABLE auth_sessions(token TEXT); INSERT INTO auth_sessions VALUES('session'); CREATE TABLE messaging_jobs(status TEXT); INSERT INTO messaging_jobs VALUES('processing');")
    source=tmp_path/"source.sqlite"
    backup=tmp_path/"backup.sqlite"
    restored=tmp_path/"restored.sqlite"
    from contextlib import closing
    with closing(sqlite3.connect(source)) as db:
        con.backup(db)
    copy_database(source,backup)
    monkeypatch.setenv("VISION_OFFLINE_RESTORE","1")
    copy_database(backup,restored,restore=True)
    with closing(sqlite3.connect(restored)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        assert get_policy_history(db,"1","strip")==history
        assert current_approval(db,"1","p") is None
        assert inventory(db,"1")[0]["enabled"]==0
        assert db.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()==(1,)
        assert db.execute("SELECT count(*) FROM auth_sessions").fetchone()==(0,)
        with pytest.raises(SkillPaused):
            execute_skill(db,"1",iid," a ")
        with db:
            db.execute("UPDATE ai_control SET paused=0 WHERE id=1")
        with pytest.raises(ValueError):
            set_enabled(db,"1",iid,True)
    with closing(sqlite3.connect(backup)) as db:
        assert current_approval(db,"1","p") is not None
        assert inventory(db,"1")[0]["enabled"]==1
        assert get_policy_history(db,"1","strip")==history

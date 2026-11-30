import sqlite3
from pathlib import Path
from hashlib import sha256
import pytest
from private_ai.knowledge.research_store import save_draft,get_draft
from private_ai.knowledge.reviewed_research import (
    evidence_snapshot,categorize,search_drafts,approve_claim,search_reviewed,purge_old_drafts,revoke_knowledge)

@pytest.fixture
def con():
    db=sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys=ON")
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    for name in ("006_research_drafts.sql","007_research_knowledge.sql","010_skill_proposals.sql","014_knowledge_revocation.sql"):
        db.executescript((root/name).read_text())
    db.executescript("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY,role TEXT,disabled INTEGER);"
                     "CREATE TABLE main_admin_identity(account_id INTEGER);"
                     "INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);"
                     "INSERT INTO main_admin_identity VALUES(1);")
    yield db
    db.close()

def draft(con,owner="1",body="The specification describes eight available ports."):
    sources=[dict(reference=1,url="https://example.com/report",title="Report",text=body,
                  trusted=False,normalized_text_sha256=sha256(body.encode()).hexdigest())]
    did=save_draft(con,owner,"Device specification",sources,[])
    report=get_draft(con,owner,did)["report"]
    return did,report["claims"][0]["candidate"]["candidate_id"],report["report_sha256"]

def approve(con,owner,args,parent=None):
    return approve_claim(con,owner,*args,"Reviewed source manually","Hardware",parent)

def test_review_and_duplicate(con):
    args=draft(con)
    assert search_reviewed(con,"1")==[]
    kid=approve(con,"1",args)
    assert search_reviewed(con,"1")[0]["id"]==kid
    assert search_reviewed(con,"2")==[]
    with pytest.raises(ValueError):
        approve(con,"1",args)

def test_user_and_stale_review(con):
    with pytest.raises(PermissionError):
        approve(con,"2",draft(con,"2"))
    did,cid,digest=draft(con)
    with pytest.raises(ValueError):
        approve(con,"1",(did,cid,"0"*64))
    assert not search_reviewed(con,"1")

def test_evidence_tampering(con):
    args=draft(con)
    assert evidence_snapshot(con,"2",args[0]) is None
    with con:
        con.execute("UPDATE research_draft_sources SET source_text='Changed'")
    with pytest.raises(ValueError):
        approve(con,"1",args)

def test_category_and_versions(con):
    args=draft(con)
    assert categorize(con,"1",args[0],"Hardware")
    assert len(search_drafts(con,"1","Device","Hardware"))==1
    assert not search_drafts(con,"2")
    first=approve(con,"1",args)
    second=approve(con,"1",draft(con,body="The revised specification describes six available ports."),first)
    assert [r["id"] for r in search_reviewed(con,"1")]==[second]
    assert len(search_reviewed(con,"1",include_history=True))==2

def test_retention_preserves_reviewed_sources(con):
    args=draft(con)
    approve(con,"1",args)
    old=draft(con,body="The manual describes a separate expansion connector.")
    with con:
        con.execute("UPDATE research_drafts SET created_at='2000-01-01 00:00:00'")
    assert purge_old_drafts(con,"1",30)==1
    assert evidence_snapshot(con,"1",args[0])
    assert evidence_snapshot(con,"1",old[0]) is None
    assert con.execute("SELECT count(*) FROM research_draft_sources").fetchone()[0]==1


def test_reviewed_retrieval_rejects_normalized_equivalent_tampering(con):
    approve(con,"1",draft(con))
    with con:
        con.execute("UPDATE research_knowledge_versions SET content=upper(content)")
    with pytest.raises(ValueError,match="evidence mismatch"):
        search_reviewed(con,"1")


def test_reviewed_retrieval_rejects_citation_tampering(con):
    approve(con,"1",draft(con))
    with con:
        con.execute("UPDATE research_knowledge_versions SET citations_json='[]'")
    with pytest.raises(ValueError,match="citation mismatch"):
        search_reviewed(con,"1")


def test_reviewed_read_preserves_caller_transaction(con):
    approve(con,"1",draft(con))
    con.execute("BEGIN")
    con.execute("UPDATE research_knowledge_versions SET category='Temporary'")
    assert search_reviewed(con,"1")[0]["category"]=="Temporary"
    assert con.in_transaction
    con.rollback()
    assert search_reviewed(con,"1")[0]["category"]=="Hardware"
    assert not con.in_transaction


def test_reviewed_retrieval_consistent_during_concurrent_change(con,tmp_path,monkeypatch):
    from private_ai.knowledge import reviewed_research as module
    approve(con,"1",draft(con))
    filename=tmp_path/"knowledge.sqlite"
    reader=sqlite3.connect(filename)
    writer=sqlite3.connect(filename)
    try:
        con.backup(reader)
        reader.execute("PRAGMA journal_mode=WAL")
        original=module.evidence_snapshot
        def change_before_evidence(db,owner,did):
            with writer:
                writer.execute("UPDATE research_draft_sources SET source_text='Changed'")
            return original(db,owner,did)
        monkeypatch.setattr(module,"evidence_snapshot",change_before_evidence)
        assert len(search_reviewed(reader,"1"))==1
        assert not reader.in_transaction
        monkeypatch.setattr(module,"evidence_snapshot",original)
        with pytest.raises(ValueError,match="Source integrity mismatch"):
            search_reviewed(reader,"1")
        assert not reader.in_transaction
    finally:
        reader.close()
        writer.close()


def test_evidence_snapshot_consistent_during_concurrent_change(con,tmp_path,monkeypatch):
    from private_ai.knowledge import reviewed_research as module
    did,_,_=draft(con)
    filename=tmp_path/"evidence.sqlite"
    reader=sqlite3.connect(filename)
    writer=sqlite3.connect(filename)
    try:
        con.backup(reader)
        reader.execute("PRAGMA journal_mode=WAL")
        original=module.get_draft
        def change_after_report(db,owner,draft_id):
            report=original(db,owner,draft_id)
            with writer:
                writer.execute("UPDATE research_draft_sources SET source_text='Changed'")
            return report
        monkeypatch.setattr(module,"get_draft",change_after_report)
        assert len(evidence_snapshot(reader,"1",did)["sources"])==1
        assert not reader.in_transaction
        monkeypatch.setattr(module,"get_draft",original)
        with pytest.raises(ValueError,match="Source integrity mismatch"):
            evidence_snapshot(reader,"1",did)
        assert not reader.in_transaction
    finally:
        reader.close()
        writer.close()


def test_reviewed_filters_and_bounds(con):
    first=approve(con,"1",draft(con))
    second=approve_claim(con,"1",*draft(con,body="The manual describes a separate expansion connector."),"Reviewed","Connectivity")
    assert [x["id"] for x in search_reviewed(con,"1",category=" Hardware ")]==[first]
    assert [x["id"] for x in search_reviewed(con,"1",category="Connectivity",query="connector")]==[second]
    assert len(search_reviewed(con,"1",limit=1))==1
    assert search_reviewed(con,"2",category="Hardware")==[]
    for limit in (0,101,True,"1"):
        with pytest.raises(ValueError):
            search_reviewed(con,"1",limit=limit)
    with pytest.raises(ValueError):
        search_reviewed(con,"1",include_history="false")


def test_correction_history_and_lineage(con):
    first=approve(con,"1",draft(con))
    second=approve(con,"1",draft(con,body="The revised specification describes six available ports."),first)
    history={x["id"]:x for x in search_reviewed(con,"1",include_history=True)}
    assert history[first]["revocation_reason"]=="Superseded by approved correction"
    assert history[second]["version"]==2 and history[second]["parent_id"]==first
    assert history[second]["review_note"]=="Reviewed source manually"
    with con:
        con.execute("UPDATE research_knowledge_versions SET version=3 WHERE id=?",(second,))
    with pytest.raises(ValueError,match="lineage mismatch"):
        search_reviewed(con,"1")


def test_revocation_preserves_sources_and_reason(con):
    args=draft(con)
    kid=approve(con,"1",args)
    with pytest.raises(PermissionError):
        revoke_knowledge(con,"2",kid,"Incorrect")
    with pytest.raises(ValueError):
        revoke_knowledge(con,"1",kid," ")
    assert not revoke_knowledge(con,"1","missing","Not available")
    assert revoke_knowledge(con,"1",kid,"Outdated specification")
    assert search_reviewed(con,"1")==[]
    history=search_reviewed(con,"1",include_history=True)
    assert history[0]["revoked_at"] and history[0]["revocation_reason"]=="Outdated specification"
    assert evidence_snapshot(con,"1",args[0])
    with pytest.raises(ValueError,match="already inactive"):
        revoke_knowledge(con,"1",kid,"Again")
    with pytest.raises(ValueError,match="version already exists"):
        approve(con,"1",args)


def test_full_history_verification_includes_revoked(con):
    from private_ai.knowledge.reviewed_research import verify_knowledge_history
    kid=approve(con,"1",draft(con))
    revoke_knowledge(con,"1",kid,"Outdated")
    verify_knowledge_history(con)
    with con:
        con.execute("UPDATE research_knowledge_versions SET citations_json='[]' WHERE id=?",(kid,))
    assert search_reviewed(con,"1")==[]
    with pytest.raises(ValueError,match="citation mismatch"):
        verify_knowledge_history(con)


def test_correction_conflict_preserves_previous_active_versions(con):
    first=approve(con,"1",draft(con))
    other=draft(con,body="The manual describes a separate expansion connector.")
    second=approve(con,"1",other)
    with pytest.raises(ValueError,match="Duplicate active knowledge"):
        approve(con,"1",other,first)
    assert {x["id"] for x in search_reviewed(con,"1")}=={first,second}


def test_pre_014_knowledge_history_and_upgrade(con):
    from private_ai.knowledge.reviewed_research import verify_knowledge_history
    kid=approve(con,"1",draft(con))
    con.execute("ALTER TABLE research_knowledge_versions DROP COLUMN revocation_reason")
    con.commit()
    verify_knowledge_history(con)
    root=Path(__file__).resolve().parents[1]/"database/migrations"
    con.executescript((root/"014_knowledge_revocation.sql").read_text())
    assert search_reviewed(con,"1")[0]["id"]==kid
    assert con.execute("PRAGMA foreign_key_check").fetchall()==[]
    with pytest.raises(sqlite3.IntegrityError),con:
        con.execute("UPDATE research_knowledge_versions SET revocation_reason='invalid'")

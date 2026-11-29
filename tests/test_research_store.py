from pathlib import Path
import sqlite3
from hashlib import sha256
import pytest
from private_ai.knowledge.research_store import save_draft, get_draft

SCHEMA = Path(__file__).resolve().parents[1] / "database/migrations/006_research_drafts.sql"

@pytest.fixture
def con(tmp_path):
    db = sqlite3.connect(tmp_path / "drafts.sqlite")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA.read_text(encoding="utf-8"))
    yield db
    db.close()

def sources():
    body = "The technical specification describes eight available ports."
    return [{"reference":1,"url":"https://example.com/report","title":"Report",
             "text":body,"trusted":False,
             "normalized_text_sha256":sha256(body.encode()).hexdigest()}]

def test_roundtrip_and_dedup(con):
    draft = save_draft(con,"admin-a","Question",sources(),[])
    assert save_draft(con,"admin-a","Question",sources(),[]) == draft
    other = save_draft(con,"admin-b","Question",sources(),[])
    assert other != draft
    assert get_draft(con,"admin-b",draft) is None
    stored = get_draft(con,"admin-a",draft)
    assert stored["status"] == "awaiting_review"
    assert not stored["report"]["eligible_for_knowledge_promotion"]
    assert not stored["report"]["eligible_for_skill_installation"]
    assert con.execute("SELECT count(*) FROM research_draft_sources").fetchone()[0] == 2

def test_rollback_on_source_failure(con):
    con.execute("CREATE TRIGGER reject_source BEFORE INSERT ON research_draft_sources "
                "BEGIN SELECT RAISE(ABORT,'test failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        save_draft(con,"admin-a","Question",sources(),[])
    assert con.execute("SELECT count(*) FROM research_drafts").fetchone()[0] == 0
    assert not con.in_transaction

def test_tampered_report_rejected(con):
    draft = save_draft(con,"admin-a","Question",sources(),[])
    with con:
        con.execute("UPDATE research_drafts SET report_json='{}' WHERE id=?",(draft,))
    with pytest.raises(ValueError):
        get_draft(con,"admin-a",draft)

def test_foreign_keys_required(con):
    con.execute("PRAGMA foreign_keys=OFF")
    with pytest.raises(RuntimeError):
        save_draft(con,"admin-a","Question",sources(),[])

def test_nested_transaction_rejected(con):
    con.execute("BEGIN")
    with pytest.raises(RuntimeError):
        save_draft(con,"admin-a","Question",sources(),[])
    assert con.in_transaction
    con.rollback()

@pytest.mark.parametrize("owner",["","  ",None,"a"*129,"a\x00b"])
def test_invalid_owner(con,owner):
    with pytest.raises(ValueError):
        save_draft(con,owner,"Question",sources(),[])

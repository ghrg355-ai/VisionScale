import sqlite3
import pytest
from private_ai.personalities.common_chat import schema, target, scoped_notes

def test_identity_and_memory_isolation():
    con=sqlite3.connect(":memory:")
    con.executescript("""
      CREATE TABLE messaging_jobs(id TEXT PRIMARY KEY, account_id INTEGER);
      CREATE TABLE communications(request_id TEXT PRIMARY KEY);
      CREATE TABLE personality_notes(id INTEGER PRIMARY KEY, account INTEGER, scope TEXT, body TEXT);
      INSERT INTO messaging_jobs VALUES ('old',1);
      INSERT INTO communications VALUES ('old');
      INSERT INTO personality_notes VALUES (1,1,'male','male only'),(2,1,'female','female only'),(3,1,'shared','both'),(4,2,'shared','other admin');
    """)
    schema(con)
    schema(con)
    assert target(con,1,'old') is None
    con.execute("INSERT INTO messaging_jobs VALUES ('new',1,'female')")
    assert target(con,1,'new')=='female'
    with pytest.raises(ValueError): target(con,2,'new')
    with pytest.raises(sqlite3.IntegrityError): con.execute("INSERT INTO messaging_jobs VALUES ('bad',1,'both')")
    assert scoped_notes(con,1,'male')==[('shared','both'),('male','male only')]
    assert scoped_notes(con,1,'female')==[('shared','both'),('female','female only')]
    assert con.execute("SELECT personality FROM communications WHERE request_id='old'").fetchone()==(None,)

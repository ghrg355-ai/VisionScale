import sqlite3
import pytest
from private_ai.memory.context_fence import schema

@pytest.fixture
def con():
    c=sqlite3.connect(":memory:")
    c.executescript("""
        CREATE TABLE messaging_jobs(id TEXT PRIMARY KEY,conversation_id TEXT,status TEXT,response TEXT,updated_at TEXT);
        CREATE TABLE memory_config(id INTEGER PRIMARY KEY,enabled INTEGER);
        CREATE TABLE long_memory(id INTEGER PRIMARY KEY,conversation_id TEXT,approved INTEGER,content TEXT,category TEXT,priority INTEGER);
        CREATE TABLE knowledge_sources(id INTEGER PRIMARY KEY,url TEXT,title TEXT);
        CREATE TABLE knowledge(id INTEGER PRIMARY KEY,source_id INTEGER,approved INTEGER,content TEXT,title TEXT,category TEXT,level TEXT);
        INSERT INTO memory_config VALUES(1,1);
        INSERT INTO long_memory VALUES(1,'a',1,'fact','fact',1);
        INSERT INTO knowledge_sources VALUES(1,'https://example.org','source');
        INSERT INTO knowledge VALUES(1,1,1,'fact','title','category','basic');
        INSERT INTO messaging_jobs VALUES('a','a','processing','partial',NULL),('b','b','processing','partial',NULL),('q','a','queued',NULL,NULL),('done','a','completed','answer',NULL);
    """)
    schema(c)
    schema(c)
    c.commit()
    yield c
    c.close()

@pytest.mark.parametrize("sql,expected",[
    ("UPDATE long_memory SET approved=0 WHERE id=1",{"a"}),
    ("DELETE FROM long_memory WHERE id=1",{"a"}),
    ("UPDATE long_memory SET content='new' WHERE id=1",{"a"}),
    ("UPDATE long_memory SET approved=1 WHERE id=1",set()),
    ("UPDATE knowledge SET approved=0 WHERE id=1",{"a","b"}),
    ("DELETE FROM knowledge WHERE id=1",{"a","b"}),
    ("UPDATE knowledge SET content='new' WHERE id=1",{"a","b"}),
    ("UPDATE knowledge_sources SET url='https://example.com' WHERE id=1",{"a","b"}),
    ("UPDATE memory_config SET enabled=0 WHERE id=1",{"a","b"}),
    ("UPDATE memory_config SET enabled=1 WHERE id=1",set()),
])
def test_context_fence(con,sql,expected):
    con.execute(sql)
    assert {r[0] for r in con.execute("SELECT id FROM messaging_jobs WHERE status='cancelled' AND response IS NULL")}==expected
    assert con.execute("SELECT status,response FROM messaging_jobs WHERE id='done'").fetchone()==("completed","answer")
    assert con.execute("SELECT status FROM messaging_jobs WHERE id='q'").fetchone()==("queued",)
    con.rollback()
    assert con.execute("SELECT COUNT(*) FROM messaging_jobs WHERE status='processing'").fetchone()[0]==2

import sqlite3
import pytest
from private_ai.personalities.model_routing import schema,bind,bound_model

def test_revision_and_immutable_binding(monkeypatch):
    monkeypatch.setenv("VISION_MODEL","local")
    with sqlite3.connect(":memory:") as con:
        con.executescript("""
        CREATE TABLE messaging_jobs(id TEXT PRIMARY KEY,status TEXT,response TEXT,updated_at TEXT);
        CREATE TABLE model_config(id INTEGER,name TEXT);
        CREATE TABLE departments(name TEXT,enabled INTEGER);
        CREATE TABLE specialized_assistants(id TEXT,department TEXT,model TEXT,enabled INTEGER);
        CREATE TABLE job_assistant_config(job_id TEXT,assistant_id TEXT,department TEXT,model TEXT);
        """)
        schema(con)
        con.execute("INSERT INTO messaging_jobs VALUES ('job','queued',NULL,NULL)")
        bind(con,"job")
        assert bound_model(con,"job")=="local"
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE job_model_binding SET model='other'")
        con.execute("INSERT INTO model_config VALUES (1,'other')")
        con.execute("DELETE FROM model_config")
        assert con.execute("SELECT status FROM messaging_jobs").fetchone()[0]=="cancelled"
        with pytest.raises(ValueError): bound_model(con,"job")
        schema(con)
        con.execute("INSERT INTO messaging_jobs VALUES ('new','queued',NULL,NULL)")
        bind(con,"new")
        assert bound_model(con,"new")=="local"
        monkeypatch.setenv("VISION_MODEL","changed")
        with pytest.raises(ValueError): bound_model(con,"new")

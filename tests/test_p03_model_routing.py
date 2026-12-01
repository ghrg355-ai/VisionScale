import io
import json
import sqlite3
import pytest
from private_ai.personalities.model_routing import selected_model, resolve_route
from private_ai.models.private_ai import respond
from private_ai.communication.token_streamer import stream_response

def test_shared_route_configuration(monkeypatch):
    monkeypatch.setenv("VISION_MODEL","environment-model")
    with sqlite3.connect(":memory:") as con:
        con.executescript("""
        CREATE TABLE model_config(id INTEGER,name TEXT);
        CREATE TABLE departments(name TEXT,enabled INTEGER);
        CREATE TABLE specialized_assistants(id TEXT,department TEXT,model TEXT,enabled INTEGER);
        CREATE TABLE job_assistant_config(job_id TEXT,assistant_id TEXT,department TEXT,model TEXT);
        INSERT INTO departments VALUES ('Communication',1);
        INSERT INTO specialized_assistants VALUES ('assistant','Communication','',1);
        INSERT INTO job_assistant_config VALUES ('job','assistant','Communication','environment-model');
        """)
        assert selected_model(con)=="environment-model"
        assert resolve_route(con,"job")==("assistant","Communication","environment-model")
        assert resolve_route(con,"other") is None
        con.execute("INSERT INTO model_config VALUES (1,'new-model')")
        with pytest.raises(ValueError): resolve_route(con,"job")
        con.execute("UPDATE specialized_assistants SET model='environment-model'")
        assert resolve_route(con,"job")[2]=="environment-model"
        con.execute("UPDATE departments SET enabled=0")
        with pytest.raises(ValueError): resolve_route(con,"job")

@pytest.mark.parametrize("personality",["male","female"])
def test_explicit_empty_model_never_falls_back(monkeypatch,personality):
    monkeypatch.setenv("VISION_MODEL","fallback")
    monkeypatch.setattr("urllib.request.urlopen",lambda *a,**k:pytest.fail("unexpected inference"))
    assert respond("hello","",personality)["status"]=="unconfigured"
    assert stream_response("hello","",lambda _:True,personality)["status"]=="unconfigured"

@pytest.mark.parametrize("personality",["male","female"])
@pytest.mark.parametrize("body",[{"response":""},{"response":4},{"response":"partial","done":False},{"response":"answer","error":"failed"},[]])
def test_nonstream_invalid_output(monkeypatch,personality,body):
    monkeypatch.setattr("urllib.request.urlopen",lambda *a,**k:io.BytesIO(json.dumps(body).encode()))
    with pytest.raises(ValueError): respond("hello","local",personality)

@pytest.mark.parametrize("personality",["male","female"])
def test_nonstream_profile(monkeypatch,personality):
    def transport(req,timeout):
        payload=json.loads(req.data)
        assert payload["model"]=="local"
        assert personality.capitalize()+" AI" in payload["system"]
        return io.BytesIO(b'{"response":"answer","done":true}')
    monkeypatch.setattr("urllib.request.urlopen",transport)
    assert respond("hello","local",personality)=={"status":"ok","message":"answer"}

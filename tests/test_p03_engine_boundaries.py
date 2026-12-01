"""Regression contracts for both personalities on the shared engine."""
import io
import json
import sqlite3
import pytest
from private_ai.personalities import common_chat
from private_ai.communication import token_streamer as stream

@pytest.mark.parametrize("initial,replacement", [("male","female"),("female","male"),("male",None),(None,"female")])
def test_queued_personality_cannot_be_retargeted(initial,replacement):
    with sqlite3.connect(":memory:") as con:
        con.execute("CREATE TABLE messaging_jobs(id TEXT PRIMARY KEY, account_id INTEGER)")
        con.execute("CREATE TABLE communications(id INTEGER PRIMARY KEY)")
        common_chat.schema(con)
        con.execute("INSERT INTO messaging_jobs(id,account_id,personality) VALUES ('job',1,?)",(initial,))
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE messaging_jobs SET personality=? WHERE id='job'",(replacement,))
        assert common_chat.target(con,1,"job")==initial
        common_chat.schema(con)
        con.execute("UPDATE messaging_jobs SET personality=? WHERE id='job'",(initial,))

@pytest.mark.parametrize("personality",["male","female"])
def test_shared_transport_preserves_identity(monkeypatch,personality):
    def open_model(req,timeout):
        payload=json.loads(req.data)
        assert payload["model"]=="local-model"
        assert personality.capitalize()+" AI" in payload["system"]
        return io.BytesIO(b'{"response":"answer","done":true}\n')
    monkeypatch.setattr(stream.urllib.request,"urlopen",open_model)
    assert stream.stream_response("hello","local-model",lambda _:True,personality)=={"status":"ok","message":"answer"}

@pytest.mark.parametrize("personality",["male","female"])
@pytest.mark.parametrize("body",[b'{"response":"","done":true}\n',b'{"response":" ","done":true}\n',b'{"response":"answer","done":1}\n',b'[]\n',b'{"response":4,"done":true}\n',b'{"response":"partial"}\n'])
def test_invalid_stream_fails_closed(monkeypatch,personality,body):
    monkeypatch.setattr(stream.urllib.request,"urlopen",lambda *a,**k:io.BytesIO(body))
    assert stream.stream_response("hello","local-model",lambda _:True,personality)["status"]=="error"

def test_stream_frame_limit(monkeypatch):
    monkeypatch.setattr(stream,"MAX_FRAMES",2)
    monkeypatch.setattr(stream.urllib.request,"urlopen",lambda *a,**k:io.BytesIO(b'{"response":"a"}\n{"response":"b"}\n{"response":"c","done":true}\n'))
    assert stream.stream_response("hello","local-model",lambda _:True,"male")=={"status":"error","message":"ab"}

def test_stream_deadline_after_read(monkeypatch):
    times=iter([0,0,181])
    monkeypatch.setattr(stream.time,"monotonic",lambda:next(times))
    monkeypatch.setattr(stream.urllib.request,"urlopen",lambda *a,**k:io.BytesIO(b'{"response":"late","done":true}\n'))
    assert stream.stream_response("hello","local-model",lambda _:pytest.fail("Expired output checkpointed"),"female")["status"]=="error"

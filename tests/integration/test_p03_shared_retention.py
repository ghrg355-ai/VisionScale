from contextlib import closing
from werkzeug.security import generate_password_hash
from app import app,db
from private_ai.memory.short_term_memory import load_context
from backend.repositories.conversation_repository import fork
from backend.services.streaming_service import checkpoint
from backend.services.messaging_service import recover
H={"X-Vision-Request":"1"}

def test_retention_clear_branch_and_recovery(tmp_path,monkeypatch):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    with closing(db()) as con,con:
        account=con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),)).lastrowid
    c=app.test_client()
    assert c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code==200
    cid=c.post("/api/conversations",json={"title":"Retention"},headers=H).get_json()["id"]
    other=c.post("/api/conversations",json={"title":"Other"},headers=H).get_json()["id"]
    with closing(db()) as con,con:
        for rid,p,age,scope in (("old","male","-2 months",cid),("recent","male","-1 day",cid),("female","female","-1 day",cid),("other","female","-1 day",other)):
            con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms,created_at,personality) VALUES (?,?,?,'Communication','test','ok',1,datetime('now',?),?)",(rid,rid,"answer",age,p))
            con.execute("INSERT INTO conversation_messages VALUES (?,?)",(scope,rid))
        assert [e["user"] for e in load_context(con,cid,account=account)]==["recent","female"]
        assert load_context(con,cid,account=account+99)==[]
    p="/api/ai/personality-workspace"
    assert c.put(p+"/retention",json={"months":12,"confirmed":True},headers=H).status_code==200
    with closing(db()) as con:
        assert [e["user"] for e in load_context(con,cid,account=account)]==["recent","female"]
    job=c.post("/api/messaging/jobs",json={"conversation_id":cid,"client_id":"retention-active-job","prompt":"Hello"},headers=H).get_json()["job"]["id"]
    with closing(db()) as con,con:
        con.execute("UPDATE messaging_jobs SET status='processing',response='partial' WHERE id=?",(job,))
    result=c.post(p+"/clear",json={"personality":"male","confirmed":True},headers=H)
    assert result.status_code==200
    assert result.get_json()["excluded_context"]==2
    assert not checkpoint(db,account,job,"late")
    with closing(db()) as con,con:
        assert con.execute("SELECT status,response FROM messaging_jobs WHERE id=?",(job,)).fetchone()==("cancelled",None)
        assert [e["user"] for e in load_context(con,cid,account=account)]==["female"]
        assert [e["user"] for e in load_context(con,other,account=account)]==["other"]
        branch,_=fork(con,cid,"female",account,"branch",None)
        assert [e["user"] for e in load_context(con,branch,account=account)]==["female"]
        assert con.execute("SELECT count(*) FROM conversation_messages WHERE conversation_id=?",(cid,)).fetchone()[0]==3
    recover(db)
    assert c.get("/api/messaging/jobs/"+job).get_json()["job"]["status"]=="cancelled"

def test_chat_model_only_receives_selected_personality_history(tmp_path, monkeypatch):
    import os
    from workers.messaging_worker import tick

    monkeypatch.setenv("VISION_DB", str(tmp_path / "personality-visibility.db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP", "1")
    monkeypatch.setenv("VISION_MODEL", "visibility-fixture")
    with closing(db()) as con, con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
                    (generate_password_hash("test-password-123"),))
        con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
        con.execute("UPDATE memory_config SET enabled=1 WHERE id=1")
    c = app.test_client()
    assert c.post("/api/auth/login", json={"username":"admin","password":"test-password-123"}, headers=H).status_code == 200
    assert c.patch("/api/administration/ai", json={"enabled":True,"permissions":{"conversation_assistance":True}}, headers=H).status_code == 200
    cid = c.post("/api/conversations", json={"title":"History visibility"}, headers=H).get_json()["id"]
    captured = []

    def respond(prompt, model, checkpoint, personality=None):
        assert model == os.environ["VISION_MODEL"]
        captured.append((personality, prompt))
        marker = {(None):"ORCHID-LEGACY", "male":"MAPLE-ALPHA", "female":"CEDAR-BRAVO"}[personality]
        assert checkpoint(marker)
        return {"status":"ok","message":marker}

    monkeypatch.setattr("private_ai.communication.token_streamer.stream_response", respond)
    for index, personality in enumerate([None, "male", "female", "male", "female", None]):
        message = {"conversation_id":cid,"client_id":f"visibility-fixture-{index}","prompt":f"Say hello, turn {index}."}
        if personality:
            message["personality"] = personality
        job = c.post("/api/messaging/jobs", json=message, headers=H)
        assert job.status_code == 202
        assert tick()
        jid = job.get_json()["job"]["id"]
        assert c.get("/api/messaging/jobs/"+jid).get_json()["job"]["status"] == "completed"

    assert [p for p, _ in captured] == [None, "male", "female", "male", "female", None]
    assert "ORCHID-LEGACY" not in captured[1][1]
    assert "MAPLE-ALPHA" not in captured[2][1] and "ORCHID-LEGACY" not in captured[2][1]
    for (_, prompt), own, excluded in zip(captured[3:],
        ["MAPLE-ALPHA","CEDAR-BRAVO","ORCHID-LEGACY"],
        [("CEDAR-BRAVO","ORCHID-LEGACY"),("MAPLE-ALPHA","ORCHID-LEGACY"),("MAPLE-ALPHA","CEDAR-BRAVO")]):
        assert own in prompt
        assert all(marker not in prompt for marker in excluded)

    history = c.get("/api/conversations/"+cid+"/messages").get_json()["messages"]
    assert len(history) == 6
    assert {entry["response"] for entry in history} == {"MAPLE-ALPHA","CEDAR-BRAVO","ORCHID-LEGACY"}

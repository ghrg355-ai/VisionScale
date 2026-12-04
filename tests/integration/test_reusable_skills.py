from contextlib import closing
from werkzeug.security import generate_password_hash
from app import app, db
from workers.messaging_worker import tick

H={"X-Vision-Request":"1"}

def test_admin_approval_reuse_and_revocation(tmp_path,monkeypatch):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"reusable.db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    monkeypatch.setenv("VISION_MODEL","test-model")
    with closing(db()) as con,con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
                    (generate_password_hash("test-password-123"),))
        con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
    c=app.test_client()
    assert c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code==200
    assert c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"conversation_assistance":True}},headers=H).status_code==200
    cid=c.post("/api/conversations",json={"title":"Lesson workflow"},headers=H).get_json()["id"]
    other=c.post("/api/conversations",json={"title":"Other chat"},headers=H).get_json()["id"]
    seen=[]
    def answer(prompt,model,checkpoint,personality=None):
        seen.append((prompt,personality))
        if "Revoke now" in prompt:
            assert c.post(decision,json={**approve,"decision":"revoke"},headers=H).status_code==200
            assert not checkpoint("Suppressed late response")
        else:
            assert checkpoint("Completed sample")
        return {"status":"ok","message":"Completed sample"}
    monkeypatch.setattr("private_ai.communication.token_streamer.stream_response",answer)
    jobs="/api/messaging/jobs"
    start={"conversation_id":cid,"client_id":"reusable-original-task","prompt":"A simple lesson","personality":"male"}
    r=c.post(jobs,json=start,headers=H)
    assert r.status_code==202
    assert tick()
    record=c.get(jobs+"/"+r.get_json()["job"]["id"]).get_json()["job"]
    group="/api/ai/reusable-skills"
    assert app.test_client().get(group).status_code in (401,403)
    draft={"cid":cid,"source":record["request_id"],"name":"Short lesson recipe",
           "steps":"Give a Bengali explanation and one evidence-based question.","worked":"The owner reviewed the worked example."}
    assert c.post(group,json={**draft,"cid":other},headers=H).status_code==404
    saved=c.post(group,json=draft,headers=H).get_json()["skill"]
    assert saved["status"]=="draft" and saved["profile"]=="male"
    assert c.post(group,json=draft,headers=H).get_json()["skill"]["id"]==saved["id"]
    guided={**start,"everyday_skill":saved["id"],"client_id":"reusable-with-draft"}
    assert c.post(jobs,json=guided,headers=H).status_code==403
    assert saved["id"] not in [x["id"] for x in c.get("/api/ai/everyday-skills").get_json()["skills"]]
    decision=group+"/"+saved["id"]+"/decision"
    approve={"digest":saved["digest"],"decision":"approve","confirm":True}
    assert c.post(decision,json={**approve,"confirm":False},headers=H).status_code==400
    assert c.post(decision,json={**approve,"digest":"wrong"},headers=H).status_code==400
    assert c.post(decision,json=approve,headers=H).get_json()["skill"]["status"]=="approved"
    assert saved["id"] in [x["id"] for x in c.get("/api/ai/everyday-skills").get_json()["skills"]]
    for profile in ("male","female"):
        data={**guided,"conversation_id":other,"client_id":"reusable-approved-"+profile,"personality":profile}
        res=c.post(jobs,json=data,headers=H)
        assert res.status_code==202,res.get_json()
        assert tick()
        assert c.get(jobs+"/"+res.get_json()["job"]["id"]).get_json()["job"]["status"]=="completed"
        assert seen[-1][1]==profile and draft["steps"] in seen[-1][0] and "advisory guidance only" in seen[-1][0]
    request=c.post(jobs,json={**guided,"client_id":"reusable-revoke-in-worker","prompt":"Revoke now"},headers=H).get_json()["job"]
    assert tick()
    stopped=c.get(jobs+"/"+request["id"]).get_json()["job"]
    assert stopped["status"]=="cancelled" and stopped["response"] is None and stopped["request_id"] is None
    assert c.post(jobs,json={**guided,"client_id":"reusable-after-revoke"},headers=H).status_code==403
    assert c.post(decision,json=approve,headers=H).status_code==400
    assert saved["id"] not in [x["id"] for x in c.get("/api/ai/everyday-skills").get_json()["skills"]]
    assert len(c.get("/api/conversations/"+other+"/messages").get_json()["messages"])==2
    with closing(db()) as con:
        assert con.execute("SELECT COUNT(*) FROM ai_admin_execution").fetchone()[0]==0

from contextlib import closing
from werkzeug.security import generate_password_hash
from app import app, db
from workers.messaging_worker import tick

H={"X-Vision-Request":"1"}

def test_equal_advisory_skill_access_without_execution(tmp_path,monkeypatch):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"skills.sqlite"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    monkeypatch.setenv("VISION_MODEL","advisory-fixture")
    with closing(db()) as con,con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
                    (generate_password_hash("test-password-123"),))
        con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
    c=app.test_client()
    assert app.test_client().get("/api/ai/everyday-skills").status_code in (401,403)
    assert c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code==200
    assert c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"conversation_assistance":True}},headers=H).status_code==200
    cid=c.post("/api/conversations",json={"title":"Everyday skills"},headers=H).get_json()["id"]
    items=c.get("/api/ai/everyday-skills").get_json()["skills"]
    assert [s["id"] for s in items]==["study","technician","teaching-script","narrated-video","office","writing","research-evidence","research-ideas","research-plan","release-evidence","feature-acceptance","competitor-analysis","approval-brief","upload-preflight"]
    assert [(s.get("catalogue_id"), s.get("manifest_revision")) for s in items[-3:]] == [
        ("AI-1001",1), ("AI-1002",1), ("AI-1003",1)]
    calls=[]
    def fake(prompt,model,checkpoint,personality=None):
        calls.append((prompt,model,personality))
        assert checkpoint('Advice recorded')
        return {"status":"ok","message":"Advice recorded"}
    monkeypatch.setattr("private_ai.communication.token_streamer.stream_response",fake)
    url="/api/messaging/jobs"
    base={"conversation_id":cid,"client_id":"everyday-fixture-000","prompt":"Generate a video plan in Bengali.","personality":"male"}
    assert c.post(url,json={**base,"everyday_skill":"absent"},headers=H).status_code==400
    assert c.post(url,json={**base,"personality":None,"everyday_skill":"narrated-video"},headers=H).status_code==400
    assert c.post(url,json=base,headers=H).status_code==409
    for index, item in enumerate(items):
        skill=item["id"]
        for personality in ("male","female"):
            d={**base,"client_id":f"everyday-fixture-{index}-{personality}",
               "everyday_skill":skill,"personality":personality}
            r=c.post(url,json=d,headers=H)
            assert r.status_code==202,r.get_json()
            job=r.get_json()["job"]["id"]
            assert c.post(url,json=d,headers=H).get_json()["job"]["id"]==job
            if index==0:
                assert c.post(url,json={**d,"everyday_skill":"office"},headers=H).status_code==409
            assert tick()
            assert c.get(url+"/"+job).get_json()["job"]["status"]=="completed"
            prompt,model,chosen=calls[-1]
            assert chosen==personality and model=="advisory-fixture"
            assert "Department: Communication" in prompt and "Do not run tools, access the internet" in prompt
            assert d["prompt"] in prompt
            if skill=="research-evidence": assert "Never assume republished text is independent" in prompt
            if skill=="research-ideas":
                assert "a simple baseline" in prompt and "a result that would count against the idea" in prompt
                assert "Label novelty as unverified" in prompt and "do not invent citations" in prompt
            if skill=="release-evidence":
                assert "Verified in stated scope, Failed, or Not checked" in prompt
                assert "Do not generalize mock or partial results" in prompt
                assert "do not execute commands" in prompt
            if skill=="feature-acceptance":
                assert "the behavior that must stay intact" in prompt
                assert "the smallest safe check that could fail" in prompt
                assert "tests not yet run from observed results" in prompt
            if skill=="competitor-analysis":
                assert "using only public excerpts the admin supplied" in prompt
                assert "mark missing or outdated evidence" in prompt
            if skill=="approval-brief":
                assert "label the brief Not approved" in prompt and "Do not approve, revoke, execute" in prompt
            if skill=="upload-preflight":
                assert "label the output Draft only" in prompt and "upload, publish, schedule" in prompt
            if skill=="narrated-video":
                assert "start time and duration, framing or motion" in prompt
                assert "otherwise mark synchronization unverified" in prompt
                assert "Respect requests to omit narration or subtitles" in prompt
                assert "flag assets needing permission or attribution" in prompt
                assert "not a generated video or audio file" in prompt
    with closing(db()) as con:
        assert con.execute("SELECT COUNT(*) FROM private_research_jobs").fetchone()[0]==0
        assert con.execute("SELECT COUNT(*) FROM ai_admin_approvals").fetchone()[0]==0
        for table in ("private_research_schedules", "ai_upgrade_development_reviews",
                      "assistant_requests", "assistant_intents", "generated_documents", "media_jobs"):
            assert con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]==0
        assert con.execute("SELECT COUNT(*) FROM skill_registry_versions").fetchone()[0]==5

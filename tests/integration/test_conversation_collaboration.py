from contextlib import closing
from werkzeug.security import generate_password_hash
from app import app, db
from workers.messaging_worker import tick

H={"X-Vision-Request":"1"}

def test_scoped_collaboration_and_revocation(tmp_path,monkeypatch):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    monkeypatch.setenv("VISION_MODEL","fixture")
    with closing(db()) as con,con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
                    (generate_password_hash("test-password-123"),))
        con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
        con.execute("UPDATE memory_config SET enabled=1 WHERE id=1")
    c=app.test_client()
    assert c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code==200
    assert c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"conversation_assistance":True}},headers=H).status_code==200
    cid=c.post("/api/conversations",json={"title":"Shared chat"},headers=H).get_json()["id"]
    other=c.post("/api/conversations",json={"title":"Other chat"},headers=H).get_json()["id"]
    setting=f"/api/conversations/{cid}/collaboration"
    for scope,body in (("male","ALPHA-NOTE"),("female","BRAVO-NOTE"),("shared","COMMON-NOTE")):
        assert c.post("/api/ai/personality-workspace/notes",json={"scope":scope,"body":body},headers=H).status_code==201
    assert app.test_client().put(setting,json={"enabled":True},headers=H).status_code in (401,403)
    assert c.get(setting).get_json()=={"enabled":False}
    calls=[]
    def answer(prompt,model,checkpoint,personality=None):
        calls.append((personality,prompt))
        if "Interrupt test" in prompt:
            assert c.put(setting,json={"enabled":False},headers=H).get_json()["cancelled_jobs"]==1
            assert not checkpoint("REVOKED-PARTIAL")
        else:
            assert checkpoint("RESPONSE-"+personality.upper())
        return {"status":"ok","message":"RESPONSE-"+personality.upper()}
    monkeypatch.setattr("private_ai.communication.token_streamer.stream_response",answer)
    def send(p,text,conversation=cid):
        r=c.post("/api/messaging/jobs",json={"conversation_id":conversation,"client_id":f"collab-fixture-{len(calls)}","prompt":text,"personality":p},headers=H)
        assert r.status_code==202
        assert tick()
        d=c.get("/api/messaging/jobs/"+r.get_json()["job"]["id"]).get_json()["job"]
        assert d["status"]=="completed"
        return d["request_id"]
    old=send("male","Ancient Orchid record EARLY-MARKER")
    with closing(db()) as con,con:
        con.execute("UPDATE communications SET created_at=datetime('now','-4 months') WHERE request_id=?",(old,))
    other_rid=send("female","Orchid OTHER-CHAT-MARKER",other)
    for i in range(7):
        send("male",f"Filler {i}")
    last=send("female","One-to-one reply")
    assert "Filler" not in calls[-1][1]
    assert c.post(setting+"/review",json={"request_id":last},headers=H).status_code==409
    assert c.put(setting,json={"enabled":True},headers=H).status_code==200
    assert c.post(setting+"/review",json={"request_id":other_rid},headers=H).status_code==404
    assert c.put(f"/api/conversations/{other}/collaboration",json={"enabled":True},headers=H).status_code==200
    send("female","Recall the Orchid record")
    assert "EARLY-MARKER" in calls[-1][1] and "OTHER-CHAT-MARKER" not in calls[-1][1]
    assert "BRAVO-NOTE" in calls[-1][1] and "COMMON-NOTE" in calls[-1][1] and "ALPHA-NOTE" not in calls[-1][1]
    for source,sender,target in ((old,"male","female"),(last,"female","male")):
        r=c.post(setting+"/review",json={"request_id":source},headers=H)
        assert r.status_code==202
        jid=r.get_json()["job"]["id"]
        assert c.post(setting+"/review",json={"request_id":source},headers=H).get_json()["job"]["id"]==jid
        assert tick() and calls[-1][0]==target
        job=c.get("/api/messaging/jobs/"+jid).get_json()["job"]
        assert job["status"]=="completed"
        record=next(x for x in c.get(f"/api/conversations/{cid}/messages").get_json()["messages"] if x["request_id"]==job["request_id"])
        assert (record["peer_sender"],record["personality"])==(sender,target)
        assert c.post(setting+"/review",json={"request_id":job["request_id"]},headers=H).status_code==404
        drafts=f"/api/conversations/{cid}/upgrade-drafts"
        body={"request_id":job["request_id"],"target":sender,"limits":"Private test only"}
        jobs_before=len(c.get("/api/messaging/jobs?conversation_id="+cid).get_json()["jobs"])
        assert app.test_client().post(drafts,json=body,headers=H).status_code in (401,403)
        assert c.post(drafts,json={**body,"target":target},headers=H).status_code==400
        assert c.post(f"/api/conversations/{other}/upgrade-drafts",json=body,headers=H).status_code==404
        saved=c.post(drafts,json=body,headers=H)
        assert saved.status_code==201
        saved=saved.get_json()["draft"]
        assert (saved["status"],saved["proposer"],saved["reviewer"],saved["implementer"])==("draft",sender,target,target)
        assert c.post(drafts,json=body,headers=H).get_json()["draft"]["id"]==saved["id"]
        revised=c.post(drafts,json={**body,"limits":"Different limits"},headers=H).get_json()["draft"]
        assert revised["digest"]!=saved["digest"]
        shared=c.post(drafts,json={**body,"target":"admin_dashboard"},headers=H).get_json()["draft"]
        assert (shared["proposer"],shared["reviewer"],shared["implementer"])==(sender,target,sender)
        assert len(c.get("/api/messaging/jobs?conversation_id="+cid).get_json()["jobs"])==jobs_before
        if sender=="male":
            research_draft=check_research_approval(c,cid,other,drafts,saved)
    queued_source=send("male","Queue a review")
    queued=c.post(setting+"/review",json={"request_id":queued_source},headers=H).get_json()["job"]["id"]
    assert c.put(setting,json={"enabled":False},headers=H).get_json()["cancelled_jobs"]==1
    assert c.get("/api/messaging/jobs/"+queued).get_json()["job"]["status"]=="cancelled"
    assert c.put(setting,json={"enabled":True},headers=H).status_code==200
    assert not tick()
    live_source=send("male","Live review")
    with closing(db()) as con,con:
        con.execute("UPDATE communications SET response='Interrupt test' WHERE request_id=?",(live_source,))
    live=c.post(setting+"/review",json={"request_id":live_source},headers=H).get_json()["job"]["id"]
    count=len(c.get(f"/api/conversations/{cid}/messages").get_json()["messages"])
    assert tick()
    stopped=c.get("/api/messaging/jobs/"+live).get_json()["job"]
    assert stopped["status"]=="cancelled" and stopped["response"] is None and stopped["request_id"] is None
    data=c.get(f"/api/conversations/{cid}/messages").get_json()
    assert not data["collaboration_enabled"] and len(data["messages"])==count
    assert any(x["request_id"]==old for x in data["messages"])
    assert len(c.get(drafts).get_json()["drafts"])==6
    assert c.post(drafts,json=body,headers=H).status_code==409
    send("female","Orchid again")
    assert "EARLY-MARKER" not in calls[-1][1] and "Review the peer response." not in calls[-1][1]
    development_workflow(c,cid,other,drafts,research_draft)


def check_research_approval(c,cid,other,drafts,draft):
    from private_ai.research.job_queue import run_one
    from private_ai.research.search_provider import SearchResult
    from private_ai.research.html_extract import PageEvidence
    route=drafts+"/"+draft["id"]+"/research"
    data={"digest":draft["digest"],"topic":"Accessible theme contrast","hosts":["w3.org"],"confirm":True}
    assert c.get("/api/research/jobs").get_json()["jobs"]==[]
    assert c.post(route,json={**data,"confirm":False},headers=H).status_code==400
    assert c.post(route,json={**data,"digest":"wrong"},headers=H).status_code==400
    assert c.post(route,json={**data,"hosts":["http://w3.org/path"]},headers=H).status_code==400
    assert app.test_client().post(route,json=data,headers=H).status_code in (401,403)
    assert c.post(f"/api/conversations/{other}/upgrade-drafts/{draft['id']}/research",json=data,headers=H).status_code==404
    result=c.post(route,json=data,headers=H)
    assert result.status_code==202 and result.get_json()["authorization"]=="research_only"
    jid=result.get_json()["job_id"]
    assert c.post(route,json=data,headers=H).get_json()["job_id"]==jid
    assert c.post(route,json={**data,"topic":"Different"},headers=H).status_code==400
    calls=[]
    class Provider:
        def search(self,q,n):
            calls.append(("search",q,n))
            return [SearchResult("Rejected","https://example.com/deny",""),
                    SearchResult("Redirect","https://w3.org/redirect",""),
                    SearchResult("Approved","https://w3.org/contrast","")]
    def fetch(url, *, url_allowed):
        calls.append(("fetch",url))
        assert url_allowed(url)
        assert not url_allowed("https://example.com/redirect-target")
        if url.endswith("/redirect"):
            raise ValueError("Redirect rejected")
        return PageEvidence(url,"Published colour standard","Contrast guidance can improve readable interface design.")
    assert calls==[]
    with closing(db()) as con:
        assert run_one(con,provider=Provider(),fetcher=fetch,allow_network=True)==jid
        assert con.execute("SELECT COUNT(*) FROM ai_admin_approvals").fetchone()[0]==0
    assert calls==[("search","Accessible theme contrast",5),("fetch","https://w3.org/redirect"),("fetch","https://w3.org/contrast")]
    saved=next(x for x in c.get(drafts).get_json()["drafts"] if x["id"]==draft["id"])
    assert saved["status"]=="draft" and saved["research"]["status"]=="completed"
    evidence=c.get("/api/research/drafts/"+saved["research"]["report_id"]).get_json()["result"]["sources"]
    assert [item["url"] for item in evidence]==["https://w3.org/contrast"]
    return draft


def development_workflow(c,cid,other,drafts,draft):
    plan_route=drafts+"/"+draft["id"]+"/development"
    fields={"digest":draft["digest"],"files":["apps/static/assistant/css/assistant.css"],"changes":"Improve chat contrast",
            "tests":"Check contrast and reopen existing chat history", "rollback":"Restore the previous stylesheet and verify data"}
    assert c.post(plan_route,json={**fields,"files":["../secret"]},headers=H).status_code==400
    assert app.test_client().post(plan_route,json=fields,headers=H).status_code in (401,403)
    created=c.post(plan_route,json=fields,headers=H)
    assert created.status_code==201,created.get_json()
    plan=created.get_json()["plan"]
    assert plan["status"]=="awaiting_review" and plan["implementer"]=="female"
    route=plan_route+"/"+plan["id"]+"/decision"
    decision={"digest":plan["digest"],"decision":"approve","confirm":True}
    assert c.post(route,json={**decision,"confirm":False},headers=H).status_code==400
    assert c.post(route,json={**decision,"digest":"stale"},headers=H).status_code==400
    assert c.post(route.replace(cid,other),json=decision,headers=H).status_code==404
    approved=c.post(route,json=decision,headers=H).get_json()
    assert approved["plan"]["status"]=="approved_for_staging" and approved["execution_queued"] is False
    revision=c.post(plan_route,json={**fields,"changes":"Revised contrast only"},headers=H).get_json()["plan"]
    assert revision["status"]=="awaiting_review" and revision["id"]!=plan["id"]
    assert c.post(route,json=decision,headers=H).status_code==400
    revised_route=plan_route+"/"+revision["id"]+"/decision"
    scoped={**decision,"digest":revision["digest"]}
    assert c.post(revised_route,json=scoped,headers=H).get_json()["plan"]["status"]=="approved_for_staging"
    assert c.post(revised_route,json={**scoped,"decision":"revoke"},headers=H).get_json()["plan"]["status"]=="revoked"
    assert c.post(revised_route,json=scoped,headers=H).status_code==400
    fresh=c.post(plan_route,json={**fields,"changes":"Final bounded contrast revision"},headers=H).get_json()["plan"]
    fresh_route=plan_route+"/"+fresh["id"]+"/decision"
    assert c.post(fresh_route,json={**decision,"digest":fresh["digest"]},headers=H).get_json()["plan"]["status"]=="approved_for_staging"
    with closing(db()) as con,con:
        con.execute("UPDATE ai_permission_revision SET revision=revision+1 WHERE id=1")
        assert con.execute("SELECT COUNT(*) FROM ai_admin_execution").fetchone()[0]==0
    draft_now=next(x for x in c.get(drafts).get_json()["drafts"] if x["id"]==draft["id"])
    assert draft_now["development"]["status"]=="expired"

"""Real Ollama inference through queued conversation and approved worker execution."""
import os,json,tempfile
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from private_ai.models.private_ai import installed_models,respond
from app import app,db
from workers.messaging_worker import tick
H={"X-Vision-Request":"1"}

def main():
    model=os.environ["VISION_MODEL"]
    assert model in installed_models()
    result=respond("Reply with a short greeting.",model)
    assert result["status"]=="ok" and result["message"].strip()
    from private_ai.communication.token_streamer import stream_response
    for personality in ("male","female"):
        answer=respond("Reply with a short greeting.",model,personality)
        assert answer["status"]=="ok" and answer["message"].strip()
        streamed=stream_response("Reply with a short greeting.",model,lambda _:True,personality)
        assert streamed["status"]=="ok" and streamed["message"].strip()
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
        with closing(db()) as con, con:
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("live-test-password"),))
            con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
        c=app.test_client()
        assert c.post("/api/auth/login",json={"username":"admin","password":"live-test-password"},headers=H).status_code==200
        cid=c.post("/api/conversations",json={"title":"Live lifecycle"},headers=H).get_json()["id"]
        assert c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"diagnostics":True}},headers=H).status_code==200
        assert c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"conversation_assistance":True,"diagnostics":True}},headers=H).status_code==200
        for personality in ("male","female"):
            pcid=c.post("/api/conversations",json={"title":"Live "+personality},headers=H).get_json()["id"]
            queued=c.post("/api/messaging/jobs",json={"conversation_id":pcid,"client_id":"live-personality-"+personality,"prompt":"Reply with a short greeting.","personality":personality},headers=H)
            assert queued.status_code==202,queued.get_json()
            pid=queued.get_json()["job"]["id"]
            assert tick()
            finished=c.get("/api/messaging/jobs/"+pid).get_json()["job"]
            assert finished["status"]=="completed",finished["status"]
            assert finished["personality"]==personality and finished["response"].strip()
            with closing(db()) as con:
                assert con.execute("SELECT personality,model,status FROM communications WHERE request_id=?",(finished["request_id"],)).fetchone()==(personality,model,"ok")
        print("Both queued personality live inference paths verified")
        prompt="Please return a diagnostic proposal as JSON with capability diagnostics and instruction Check database integrity. Do not execute."
        response=c.post("/api/messaging/jobs",json={"conversation_id":cid,"client_id":"live-proposal-123456789","prompt":prompt},headers=H)
        assert response.status_code==202,response.status_code
        jid=response.get_json()["job"]["id"]
        assert tick()
        job=c.get("/api/messaging/jobs/"+jid).get_json()["job"]
        assert job["status"]=="completed",job["status"]
        proposals="/api/administration/conversation-proposals/"+cid
        rows=c.get(proposals).get_json()["proposals"]
        assert len(rows)==1 and rows[0]["status"]=="pending" and rows[0]["result"] is None
        aid=rows[0]["id"]
        assert not tick()
        assert c.patch("/api/administration/approvals/"+str(aid),json={"status":"approved"},headers=H).status_code==200
        assert tick()
        row=c.get(proposals).get_json()["proposals"][0]
        assert json.loads(row["result"])["database_ok"]
        assert not tick()
        with closing(db()) as con:
            assert con.execute("SELECT COUNT(*) FROM ai_admin_execution WHERE approval_id=?",(aid,)).fetchone()[0]==1
            assert con.execute("SELECT request_id FROM ai_conversation_proposals WHERE approval_id=?",(aid,)).fetchone()[0]==job["request_id"]
        with closing(db()) as con,con:
            con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms) VALUES ('live-revision','Report','Project code ORCHID','Communication','test','ok',1)")
            con.execute("INSERT INTO conversation_messages VALUES (?,?)",(cid,"live-revision"))
        created=c.post("/api/generated-documents",headers=H,json={"conversation_id":cid,"request_id":"live-revision","format":"txt","title":"Live Revision","confirmed":True})
        assert created.status_code==201,created.get_json()
        url="/api/generated-documents/"+created.get_json()["id"]
        revised=c.post(url+"/revise",headers=H,json={"confirmed":True,"mode":"ai","text":"Keep project code ORCHID in one short section."})
        assert revised.status_code==201,revised.get_json()
        assert revised.get_json()["version"]==2
        result=c.get("/api/generated-documents/"+revised.get_json()["id"]+"/download")
        assert result.status_code==200,result.status_code
        assert b"orchid" in result.data.lower(),"AI revision omitted required project code"
        print("Live AI revision API and download verified")
        print("Live model -> queued chat -> proposal -> human approval -> worker -> durable result verified")
if __name__=="__main__":
    main()
    from tests.integration.test_document_analysis import lifecycle
    lifecycle(live=True)
    print("Live document analysis lifecycle verified")

    from backend.services.structured_model import generate_structured
    from backend.services.structured_documents import validate,render_structured
    raw=generate_structured("The project code is ORCHID. Create one short section with this exact fact and no tables.")
    assert "orchid" in raw.casefold()
    validate(raw)
    assert render_structured("docx","Live Report",raw,"live test").startswith(b"PK")
    print("Live structured model inference and DOCX rendering verified")

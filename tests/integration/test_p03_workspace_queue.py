import pytest
from contextlib import closing
from werkzeug.security import generate_password_hash
from app import app,db
from backend.services.streaming_service import checkpoint

H={"X-Vision-Request":"1"}

@pytest.mark.parametrize("action",["cancel","note_create","note_edit","note_delete"])
def test_workspace_mutation_fences_actual_queue(tmp_path,monkeypatch,action):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    with closing(db()) as con,con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
    c=app.test_client()
    assert c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code==200
    assert c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"conversation_assistance":True}},headers=H).status_code==200
    url="/api/ai/personality-workspace"
    initial=c.post(url+"/notes",json={"scope":"male","body":"old note"},headers=H)
    assert initial.status_code==201
    key=initial.get_json()["id"]
    cid=c.post("/api/conversations",json={"title":"Queue fence"},headers=H).get_json()["id"]
    ids=[]
    for personality in ("male","female",None):
        data={"conversation_id":cid,"client_id":"queue-fence-test-"+str(personality),"prompt":"Hello"}
        if personality: data["personality"]=personality
        job=c.post("/api/messaging/jobs",json=data,headers=H)
        assert job.status_code==202,job.get_json()
        ids.append(job.get_json()["job"]["id"])
    with closing(db()) as con,con:
        account=con.execute("SELECT account_id FROM messaging_jobs WHERE id=?",(ids[0],)).fetchone()[0]
        con.execute("UPDATE messaging_jobs SET status='processing',response='partial' WHERE id=?",(ids[0],))
    assert app.test_client().post(url+"/cancel",json={},headers=H).status_code in (401,403)
    if action=="cancel":
        result=c.post(url+"/cancel",json={},headers=H)
        assert result.get_json()["cancelled_jobs"]==2
    elif action=="note_create":
        result=c.post(url+"/notes",json={"scope":"shared","body":"new note"},headers=H)
    elif action=="note_edit":
        result=c.patch(url+"/notes/"+str(key),json={"scope":"female","body":"updated note"},headers=H)
    else:
        result=c.delete(url+"/notes/"+str(key),json={"confirmed":True},headers=H)
    assert result.status_code in (200,201)
    assert not checkpoint(db,account,ids[0],"late token")
    for jid in ids[:2]:
        job=c.get("/api/messaging/jobs/"+jid).get_json()["job"]
        assert job["status"]=="cancelled" and job["response"] is None
    assert c.get("/api/messaging/jobs/"+ids[2]).get_json()["job"]["status"]=="queued"

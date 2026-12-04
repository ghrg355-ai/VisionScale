from contextlib import closing
import io
import json
from werkzeug.security import generate_password_hash
from app import app,db
from backend.services import document_lesson

H={"X-Vision-Request":"1"}

def test_reviewed_attachment_lesson_permission_scope_and_saved_citations(tmp_path,monkeypatch):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"lesson.db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    monkeypatch.setenv("VISION_MODEL","lesson-fixture")
    with closing(db()) as con,con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
                    (generate_password_hash("test-password-123"),))
        con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
    client=app.test_client()
    assert client.post("/api/auth/login",headers=H,json={"username":"admin","password":"test-password-123"}).status_code==200
    assert client.patch("/api/administration/ai",headers=H,json={"enabled":True,"permissions":{"conversation_assistance":True}}).status_code==200
    cid=client.post("/api/conversations",headers=H,json={"title":"Computer basics"}).get_json()["id"]
    text="Binary instructions use zero and one. An assembler translates assembly instructions."
    uploaded=client.post("/api/attachments",headers=H,data={"conversation_id":cid,"file":(io.BytesIO(text.encode()),"lesson.txt")})
    assert uploaded.status_code==201
    route="/api/attachments/"+uploaded.get_json()["id"]
    options={"personality":"female","language":"bn","level":"beginner"}
    def authorize(choice=options):
        return client.post(route+"/authorize-analysis",headers=H,json={"confirm_reviewed_text":True,"lesson":choice})
    def analyze(token,choice=options):
        return client.post(route+"/analyze",headers=H,json={"token":token,"mode":"lesson","lesson":choice,"question":"Write a lesson and quiz."})
    assert authorize().status_code==409
    monkeypatch.setattr("backend.services.malware_scan.scan",lambda *args,**kwargs:"clean")
    assert client.post(route+"/scan",headers=H,json={"confirmed":True}).status_code==200
    assert client.post(route+"/inspect",headers=H,json={}).status_code==200
    captured=[]
    result={"answer":"বাইনারি ০ ও ১ ব্যবহার করে। [Excerpt 1]"}
    def fake(request,timeout):
        captured.append(json.loads(request.data))
        return io.BytesIO(json.dumps({"response":result["answer"]}).encode())
    monkeypatch.setattr(document_lesson.urllib.request,"urlopen",fake)
    token=authorize().get_json()["token"]
    assert analyze(token,{**options,"language":"en"}).status_code==403
    assert client.post(route+"/analyze",headers=H,json={"token":token,"mode":"summary","question":""}).status_code==403
    assert captured==[]
    response=analyze(token)
    assert response.status_code==200,response.get_json()
    lesson=response.get_json()
    assert lesson["lesson"]==options and lesson["citations"]==[{"id":1,"start":0,"end":len(text)}]
    assert len(captured)==1 and "Bengali" in captured[0]["system"] and "Female AI" in captured[0]["system"]
    assert json.loads(captured[0]["prompt"])["excerpts"][0]["text"]==text
    assert analyze(token).status_code==403
    items=client.get("/api/conversations/"+cid+"/messages").get_json()["messages"]
    assert len(items)==1 and items[0]["personality"]=="female" and "Excerpt 1: characters" in items[0]["prompt"]
    assert text not in items[0]["prompt"]
    invalid=authorize({**options,"personality":"male","language":"en"}).get_json()["token"]
    result["answer"]="False source [Excerpt 99]"
    assert analyze(invalid,{**options,"personality":"male","language":"en"}).status_code==422
    assert len(client.get("/api/conversations/"+cid+"/messages").get_json()["messages"])==1
    revoked=authorize().get_json()["token"]
    assert client.post(route+"/revoke-analysis",headers=H,json={}).status_code==200
    assert analyze(revoked).status_code==403

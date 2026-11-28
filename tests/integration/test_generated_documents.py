import os,tempfile,hashlib
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db
def test_generated_document_lifecycle():
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
        with closing(db()) as con,con:
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
        c=app.test_client();h={"X-Vision-Request":"1"}
        assert c.post("/api/auth/login",headers=h,json={"username":"admin","password":"test-password-123"}).status_code==200
        cid=c.post("/api/conversations",headers=h,json={"title":"Exports"}).get_json()["id"]
        with closing(db()) as con,con:
            con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms) VALUES ('export-test','Report','ORCHID','Communication','test','ok',1)")
            con.execute("INSERT INTO conversation_messages VALUES (?,?)",(cid,"export-test"))
        payload={"conversation_id":cid,"request_id":"export-test","format":"txt","title":"Report","confirmed":False}
        assert c.post("/api/generated-documents",headers=h,json=payload).status_code==400
        payload["confirmed"]=True
        result=c.post("/api/generated-documents",headers=h,json=payload)
        assert result.status_code==201,result.get_json()
        d=result.get_json();url="/api/generated-documents/"+d["id"]
        assert app.test_client().get(url+"/download").status_code==401
        response=c.get(url+"/download")
        assert response.status_code==200 and b"ORCHID" in response.data
        assert hashlib.sha256(response.data).hexdigest()==d["sha256"]
        assert "attachment" in response.headers["Content-Disposition"]
        with closing(db()) as con,con: con.execute("UPDATE generated_documents SET content=? WHERE id=?",(b"tampered",d["id"]))
        assert c.get(url+"/download").status_code==409
        with closing(db()) as con,con: con.execute("UPDATE generated_documents SET expires_at='2000-01-01' WHERE id=?",(d["id"],))
        assert c.get(url+"/download").status_code==404
        assert c.post("/api/generated-documents/purge-expired",headers=h,json={}).get_json()["deleted"]==1

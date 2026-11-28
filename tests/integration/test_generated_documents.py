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
        with patch("backend.controllers.generated_documents.QUOTA",1):
            assert c.post("/api/generated-documents",headers=h,json=payload).status_code==409
        assert c.post("/api/generated-documents",headers=h,json={**payload,"conversation_id":"missing"}).status_code==404
        result=c.post("/api/generated-documents",headers=h,json=payload)
        assert result.status_code==201,result.get_json()
        d=result.get_json();url="/api/generated-documents/"+d["id"]
        assert app.test_client().get(url+"/download").status_code==401
        assert c.get("/api/generated-documents").get_json()["documents"][0]["id"]==d["id"]
        assert c.get("/api/generated-documents/quota").get_json()["used"]>0
        response=c.get(url+"/download")
        assert response.status_code==200 and b"ORCHID" in response.data
        assert hashlib.sha256(response.data).hexdigest()==d["sha256"]
        assert "attachment" in response.headers["Content-Disposition"]
        with closing(db()) as con,con:
            uid=con.execute("SELECT id FROM auth_accounts WHERE username='admin'").fetchone()[0]
            other=con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('other',?,'user')",(generate_password_hash("other-password-123"),)).lastrowid
            con.execute("UPDATE conversation_metadata SET owner_account_id=? WHERE conversation_id=?",(other,cid))
        assert c.get(url+"/download").status_code==404
        assert c.get("/api/generated-documents").get_json()["documents"]==[]
        assert c.delete(url,headers=h,json={}).status_code==404
        assert c.post("/api/generated-documents",headers=h,json=payload).status_code==404
        with closing(db()) as con,con:
            events={row[0] for row in con.execute("SELECT event FROM generated_document_audit")}
            assert {"download_denied","delete_denied","source_denied"}<=events
            con.execute("UPDATE conversation_metadata SET owner_account_id=? WHERE conversation_id=?",(uid,cid))
        assert c.get(url+"/versions").get_json()["versions"][0]["version"]==1
        v2=c.post(url+"/restore-version",headers=h,json={"confirmed":True})
        assert v2.status_code==201,v2.get_json()
        second=v2.get_json()["id"]
        assert v2.get_json()["version"]==2
        assert c.post(url+"/compare-version",headers=h,json={"other_id":second}).get_json()["identical"]
        assert c.delete("/api/generated-documents/"+second,headers=h,json={}).status_code==200
        v3=c.post(url+"/restore-version",headers=h,json={"confirmed":True})
        assert v3.status_code==201 and v3.get_json()["version"]==3
        assert c.delete("/api/generated-documents/"+v3.get_json()["id"],headers=h,json={}).status_code==200
        revision=c.post(url+"/revise",headers=h,json={"confirmed":True,"mode":"manual","text":"Revised ORCHID"})
        assert revision.status_code==201,revision.get_json()
        revised=revision.get_json()["id"]
        revised_url="/api/generated-documents/"+revised
        assert b"Revised ORCHID" in c.get(revised_url+"/download").data
        diff=c.post(url+"/compare-version",headers=h,json={"other_id":revised}).get_json()
        assert not diff["identical"] and "Revised ORCHID" in diff["diff"]
        with closing(db()) as con,con:
            import sqlite3
            import pytest
            with pytest.raises(sqlite3.IntegrityError):
                con.execute("DELETE FROM document_version_ledger WHERE document_id=?",(revised,))
            con.execute("UPDATE conversation_metadata SET owner_account_id=? WHERE conversation_id=?",(other,cid))
        assert c.get(revised_url+"/versions").status_code==404
        assert c.post(revised_url+"/restore-version",headers=h,json={"confirmed":True}).status_code==404
        assert c.post(revised_url+"/revise",headers=h,json={"confirmed":True,"mode":"manual","text":"Denied"}).status_code==404
        assert c.post(url+"/compare-version",headers=h,json={"other_id":revised}).status_code==404
        with closing(db()) as con,con:
            events={x[0] for x in con.execute("SELECT event FROM generated_document_audit")}
            assert {"revision_denied","version_restore_denied","version_compare_denied"}<=events
            con.execute("UPDATE conversation_metadata SET owner_account_id=? WHERE conversation_id=?",(uid,cid))
        assert c.delete(revised_url,headers=h,json={}).status_code==200
        history=c.get(url+"/versions").get_json()["history"]
        assert any(x["id"]==revised and not x["available"] for x in history)
        with closing(db()) as con,con: con.execute("UPDATE generated_documents SET content=? WHERE id=?",(b"tampered",d["id"]))
        assert c.get(url+"/download").status_code==409
        with closing(db()) as con,con: con.execute("UPDATE generated_documents SET expires_at='2000-01-01' WHERE id=?",(d["id"],))
        assert c.get(url+"/download").status_code==404
        from backend.controllers.generated_documents import cleanup_generated
        assert cleanup_generated(db)==1
        assert c.get("/api/generated-documents").get_json()["documents"]==[]

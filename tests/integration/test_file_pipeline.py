"""Cross-module private file lifecycle, retention, and recovery integration."""
import io, os, tempfile, hashlib, sqlite3
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
import pytest
from werkzeug.security import generate_password_hash
from app import app, db
from database.recovery import copy_database, verify

def test_file_pipeline():
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/source.db","VISION_LOCAL_HTTP":"1","VISION_OFFLINE_RESTORE":"1"}):
        h={"X-Vision-Request":"1"}
        with closing(db()) as con,con:
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
            con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
        c=app.test_client()
        assert c.post("/api/auth/login",headers=h,json={"username":"admin","password":"test-password-123"}).status_code==200
        cid=c.post("/api/conversations",headers=h,json={"title":"Integrated files"}).get_json()["id"]
        original=b"Project code ORCHID"
        up=c.post("/api/attachments",headers=h,data={"conversation_id":cid,"file":(io.BytesIO(original),"source.txt")})
        assert up.status_code==201
        aid=up.get_json()["id"]; url="/api/attachments/"+aid
        assert c.post(url+"/inspect",headers=h,json={}).status_code==409
        with patch("backend.services.malware_scan.scan",return_value="clean"):
            assert c.post(url+"/scan",headers=h,json={"confirmed":True}).status_code==200
        assert c.post(url+"/inspect",headers=h,json={}).status_code==200
        grant=c.post(url+"/authorize-analysis",headers=h,json={"confirm_reviewed_text":True})
        assert grant.status_code==200
        with patch("backend.controllers.document_analysis.generate",return_value="ORCHID"):
            ans=c.post(url+"/analyze",headers=h,json={"token":grant.get_json()["token"],"mode":"summary","question":""})
        assert ans.status_code==200 and ans.get_json()["answer"]=="ORCHID"
        rid=ans.get_json()["request_id"]
        assert ans.get_json()["conversation_id"]==cid
        with closing(db()) as con,con:
            assert con.execute("SELECT response FROM communications WHERE request_id=?",(rid,)).fetchone()==("ORCHID",)
            assert con.execute("SELECT conversation_id FROM conversation_messages WHERE request_id=?",(rid,)).fetchone()==(cid,)
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('other',?,'user')",(generate_password_hash("other-password-123"),))
        other=app.test_client()
        assert other.post("/api/auth/login",headers=h,json={"username":"other","password":"other-password-123"}).status_code==200
        assert other.post(url+"/scan",headers=h,json={"confirmed":True}).status_code==403
        assert other.post(url+"/inspect",headers=h,json={}).status_code==403
        assert other.post(url+"/authorize-analysis",headers=h,json={"confirm_reviewed_text":True}).status_code==403
        assert other.post(url+"/analyze",headers=h,json={"token":grant.get_json()["token"],"mode":"summary","question":""}).status_code==403
        docs={}
        for fmt in ("txt","csv","json","pdf","docx","xlsx","pptx"):
            result=c.post("/api/generated-documents",headers=h,json={"conversation_id":cid,"request_id":rid,"format":fmt,"title":"Integrated report","confirmed":True})
            assert result.status_code==201,(fmt,result.get_json())
            item=result.get_json(); did=item["id"]; docs[fmt]=did
            response=c.get("/api/generated-documents/"+did+"/download")
            assert response.status_code==200
            assert hashlib.sha256(response.data).hexdigest()==item["sha256"]
            assert app.test_client().get("/api/generated-documents/"+did+"/download").status_code==401
            assert other.get("/api/generated-documents/"+did+"/download").status_code==403
        durl="/api/generated-documents/"+docs["txt"]
        rev=c.post(durl+"/revise",headers=h,json={"confirmed":True,"mode":"manual","text":"Revised ORCHID"})
        assert rev.status_code==201
        assert c.post(durl+"/restore-version",headers=h,json={"confirmed":True}).status_code==201
        # Simulate a pre-antivirus database using a private copy, not production data.
        legacy=Path(tmp)/"legacy.db"
        copy_database(Path(tmp)/"source.db",legacy)
        with closing(sqlite3.connect(legacy)) as con,con:
            for table in ("attachment_reviews","attachment_scan_leases","attachment_scans"):
                con.execute("DROP TABLE "+table)
        with patch.dict(os.environ,{"VISION_DB":str(legacy)}):
            with closing(db()) as con:
                assert con.execute("SELECT content FROM attachment_blobs WHERE id=?",(aid,)).fetchone()==(original,)
                assert con.execute("SELECT COUNT(*) FROM attachment_scans").fetchone()[0]==0
                assert con.execute("SELECT COUNT(*) FROM generated_documents").fetchone()[0]==9
                assert con.execute("PRAGMA foreign_key_check").fetchall()==[]
            legacy_client=app.test_client()
            assert legacy_client.post("/api/auth/login",headers=h,json={"username":"admin","password":"test-password-123"}).status_code==200
            assert legacy_client.post(url+"/inspect",headers=h,json={}).status_code==409
            assert legacy_client.post(url+"/authorize-analysis",headers=h,json={"confirm_reviewed_text":True}).status_code==409
        with closing(db()) as con:
            assert con.execute("PRAGMA foreign_key_check").fetchall()==[]
            assert con.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0]==5
        copy_database(Path(tmp)/"source.db",Path(tmp)/"backup.db")
        copy_database(Path(tmp)/"backup.db",Path(tmp)/"restored.db",restore=True)
        with closing(sqlite3.connect(tmp+"/restored.db")) as con:
            verify(con)
            assert con.execute("SELECT content FROM attachment_blobs WHERE id=?",(aid,)).fetchone()==(original,)
            assert con.execute("SELECT COUNT(*) FROM generated_documents").fetchone()[0]==9
            assert con.execute("SELECT COUNT(*) FROM auth_sessions").fetchone()[0]==0
            con.execute("UPDATE generated_documents SET content=? WHERE id=?",(b"corrupted",docs["txt"]))
            with pytest.raises(ValueError,match="Generated document integrity"):
                verify(con)
            con.commit()
        with pytest.raises(ValueError,match="Generated document integrity"):
            copy_database(Path(tmp)/"restored.db",Path(tmp)/"rejected.db")
        assert not Path(tmp,"rejected.db").exists()
        with closing(db()) as con,con:
            con.execute("UPDATE attachment_retention SET expires_at='2000-01-01' WHERE id=?",(aid,))
            con.execute("UPDATE generated_documents SET expires_at='2000-01-01'")
        assert c.post(url+"/inspect",headers=h,json={}).status_code==404
        assert c.get(durl+"/download").status_code==404
        assert c.post("/api/attachments/purge-expired",headers=h,json={}).status_code==200
        from backend.controllers.generated_documents import cleanup_generated
        assert cleanup_generated(db)==9
        with closing(db()) as con:
            for table in ("attachments","attachment_blobs","attachment_scans","attachment_reviews","attachment_analysis_grants","generated_documents"):
                assert con.execute("SELECT COUNT(*) FROM "+table).fetchone()[0]==0,table
            assert con.execute("PRAGMA foreign_key_check").fetchall()==[]

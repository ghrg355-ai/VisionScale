"""Cross-module private file lifecycle, retention, and recovery integration."""
import io, os, tempfile, hashlib, sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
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
        assert other.post("/api/auth/login",headers=h,json={"username":"other","password":"other-password-123"}).status_code==401
        assert other.post(url+"/scan",headers=h,json={"confirmed":True}).status_code==401
        assert other.post(url+"/inspect",headers=h,json={}).status_code==401
        assert other.post(url+"/authorize-analysis",headers=h,json={"confirm_reviewed_text":True}).status_code==401
        assert other.post(url+"/analyze",headers=h,json={"token":grant.get_json()["token"],"mode":"summary","question":""}).status_code==401
        docs={}
        for fmt in ("txt","csv","json","pdf","docx","xlsx","pptx"):
            result=c.post("/api/generated-documents",headers=h,json={"conversation_id":cid,"request_id":rid,"format":fmt,"title":"Integrated report","confirmed":True})
            assert result.status_code==201,(fmt,result.get_json())
            item=result.get_json(); did=item["id"]; docs[fmt]=did
            response=c.get("/api/generated-documents/"+did+"/download")
            assert response.status_code==200
            assert hashlib.sha256(response.data).hexdigest()==item["sha256"]
            assert app.test_client().get("/api/generated-documents/"+did+"/download").status_code==401
            assert other.get("/api/generated-documents/"+did+"/download").status_code==401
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
            assert con.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0]==17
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
        assert c.post(url+"/inspect",headers=h,json={}).status_code==404
        assert c.get(durl+"/download").status_code==200
        assert c.post("/api/attachments/purge-expired",headers=h,json={}).status_code==200
        # Source cleanup leaves the saved conversation answer under conversation retention.
        with closing(db()) as con:
            assert con.execute("SELECT response FROM communications WHERE request_id=?", (rid,)).fetchone() == ("ORCHID",)
        assert c.get(durl+"/download").status_code==200
        with closing(db()) as con,con:
            con.execute("UPDATE generated_documents SET expires_at='2000-01-01'")
        assert c.get(durl+"/download").status_code==404
        from backend.controllers.generated_documents import cleanup_generated
        assert cleanup_generated(db)==9
        with closing(db()) as con:
            for table in ("attachments","attachment_blobs","attachment_scans","attachment_reviews","attachment_analysis_grants","generated_documents"):
                assert con.execute("SELECT COUNT(*) FROM "+table).fetchone()[0]==0,table
            assert con.execute("PRAGMA foreign_key_check").fetchall()==[]


def test_concurrent_attachment_analyses_and_exports(tmp_path, monkeypatch):
    monkeypatch.setenv("VISION_DB", str(tmp_path / "concurrent.db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP", "1")
    headers = {"X-Vision-Request": "1"}
    credentials = {"username": "admin", "password": "test-password-123"}
    with closing(db()) as con, con:
        con.execute(
            "INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
            (generate_password_hash(credentials["password"]),),
        )
        con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")

    model_barrier = Barrier(2)
    export_barrier = Barrier(2)

    def summarize(text, question):
        model_barrier.wait(timeout=15)
        return text

    def analyze_and_export(client, label):
        conversation = client.post("/api/conversations", headers=headers, json={"title": label})
        assert conversation.status_code == 201, conversation.get_json()
        cid = conversation.get_json()["id"]
        upload = client.post(
            "/api/attachments",
            headers=headers,
            data={"conversation_id": cid, "file": (io.BytesIO(label.encode()), "source.txt")},
        )
        assert upload.status_code == 201, upload.get_json()
        url = "/api/attachments/" + upload.get_json()["id"]
        scan = client.post(url + "/scan", headers=headers, json={"confirmed": True})
        assert scan.status_code == 200, scan.get_json()
        review = client.post(url + "/inspect", headers=headers, json={})
        assert review.status_code == 200, review.get_json()
        grant = client.post(
            url + "/authorize-analysis", headers=headers, json={"confirm_reviewed_text": True}
        )
        assert grant.status_code == 200, grant.get_json()
        analysis = client.post(
            url + "/analyze",
            headers=headers,
            json={"token": grant.get_json()["token"], "mode": "summary", "question": ""},
        )
        assert analysis.status_code == 200, analysis.get_json()
        result = analysis.get_json()
        assert (result["conversation_id"], result["answer"]) == (cid, label)

        export_barrier.wait(timeout=15)
        export = client.post(
            "/api/generated-documents",
            headers=headers,
            json={
                "conversation_id": cid,
                "request_id": result["request_id"],
                "format": "txt",
                "title": label,
                "confirmed": True,
            },
        )
        assert export.status_code == 201, export.get_json()
        document = export.get_json()
        download = client.get("/api/generated-documents/" + document["id"] + "/download")
        assert download.status_code == 200
        assert hashlib.sha256(download.data).hexdigest() == document["sha256"]
        return cid, result["request_id"], document["id"], download.data

    clients = [app.test_client(), app.test_client()]
    for client in clients:
        login = client.post("/api/auth/login", headers=headers, json=credentials)
        assert login.status_code == 200, login.get_json()

    labels = ("Orchid source", "Juniper source")
    with (
        patch("backend.services.malware_scan.scan", return_value="clean"),
        patch("backend.controllers.document_analysis.generate", side_effect=summarize),
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        first, second = pool.map(analyze_and_export, clients, labels)

    for index in range(3):
        assert first[index] != second[index]
    for expected, unrelated, result in ((labels[0], labels[1], first), (labels[1], labels[0], second)):
        assert expected.encode() in result[3]
        assert unrelated.encode() not in result[3]
    with closing(db()) as con:
        assert con.execute("SELECT COUNT(*) FROM conversation_messages").fetchone() == (2,)
        assert con.execute("SELECT COUNT(*) FROM generated_documents").fetchone() == (2,)
        assert con.execute("PRAGMA foreign_key_check").fetchall() == []


def test_upgrade_database_written_by_pre_antivirus_release(tmp_path, monkeypatch):
    import json
    import subprocess
    import sys

    checkout = os.environ.get("VISION_PRE_ANTIVIRUS_CHECKOUT")
    if not checkout:
        pytest.skip("Historical checkout is supplied by the verification workflow")
    path = tmp_path / "historical.db"
    monkeypatch.setenv("VISION_DB", str(path))
    monkeypatch.setenv("VISION_LOCAL_HTTP", "1")
    seed = """
import io, json
from contextlib import closing
from werkzeug.security import generate_password_hash
from app import app, db

headers = {"X-Vision-Request": "1"}
credentials = {"username": "admin", "password": "test-password-123"}
with closing(db()) as con, con:
    con.execute(
        "INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
        (generate_password_hash(credentials["password"]),),
    )
    con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
client = app.test_client()
assert client.post("/api/auth/login", headers=headers, json=credentials).status_code == 200
conversation = client.post("/api/conversations", headers=headers, json={"title": "Historical files"})
assert conversation.status_code == 201
cid = conversation.get_json()["id"]
upload = client.post(
    "/api/attachments", headers=headers,
    data={"conversation_id": cid, "file": (io.BytesIO(b"Historical source"), "historical.txt")},
)
assert upload.status_code == 201
with closing(db()) as con, con:
    con.execute(
        "INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms) "
        "VALUES ('historical-response','Historical prompt','Historical output','Communication','test','ok',1)"
    )
    con.execute("INSERT INTO conversation_messages VALUES (?, 'historical-response')", (cid,))
export = client.post(
    "/api/generated-documents", headers=headers,
    json={"conversation_id": cid, "request_id": "historical-response", "format": "txt",
          "title": "Historical export", "confirmed": True},
)
assert export.status_code == 201, export.get_json()
print(json.dumps({"attachment": upload.get_json()["id"], "export": export.get_json()["id"]}))
"""
    historical = subprocess.run(
        [sys.executable, "-c", seed], cwd=checkout, capture_output=True, text=True, timeout=30
    )
    assert historical.returncode == 0, historical.stderr
    ids = json.loads(historical.stdout)
    with closing(sqlite3.connect(path)) as con:
        assert not con.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='attachment_scans'"
        ).fetchone()

    headers = {"X-Vision-Request": "1"}
    client = app.test_client()
    assert client.post(
        "/api/auth/login", headers=headers, json={"username": "admin", "password": "test-password-123"}
    ).status_code == 200
    url = "/api/attachments/" + ids["attachment"]
    assert client.post(url + "/inspect", headers=headers, json={}).status_code == 409
    assert client.post(
        url + "/authorize-analysis", headers=headers, json={"confirm_reviewed_text": True}
    ).status_code == 409
    download = client.get("/api/generated-documents/" + ids["export"] + "/download")
    assert download.status_code == 200
    assert b"Historical output" in download.data
    with closing(db()) as con:
        assert con.execute(
            "SELECT content FROM attachment_blobs WHERE id=?", (ids["attachment"],)
        ).fetchone() == (b"Historical source",)
        assert con.execute("SELECT COUNT(*) FROM attachment_scans").fetchone() == (0,)
        assert con.execute("PRAGMA foreign_key_check").fetchall() == []

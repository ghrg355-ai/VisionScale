import io,os,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db
H={"X-Vision-Request":"1"}
class AttachmentTests(unittest.TestCase):
    def test_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            with closing(db()) as con,con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
            c=app.test_client()
            self.assertEqual(c.post("/api/auth/login",headers=H,json={"username":"admin","password":"test-password-123"}).status_code,200)
            cid=c.post("/api/conversations",headers=H,json={"title":"Files"}).get_json()["id"]
            def upload(name,data,conversation=cid,headers=H):
                return c.post("/api/attachments",headers=headers,data={"conversation_id":conversation,"file":(io.BytesIO(data),name)})
            self.assertEqual(upload("notes.txt",b"hello",headers={}).status_code,403)
            self.assertEqual(upload("../notes.txt",b"hello").status_code,400)
            self.assertEqual(upload("fake.pdf",b"hello").status_code,400)
            self.assertEqual(upload("notes.txt",b"hello","0"*32).status_code,404)
            self.assertEqual(upload("big.txt",b"x"*(5*1024*1024+1)).status_code,413)
            result=upload("notes.txt",b"hello")
            self.assertEqual(result.status_code,201)
            aid=result.get_json()["id"]
            self.assertEqual(c.get("/api/attachments?conversation_id="+cid).get_json()["attachments"][0]["status"],"quarantined")
            self.assertEqual(app.test_client().get("/api/attachments?conversation_id="+cid).status_code,401)
            with closing(db()) as con:
                self.assertEqual(con.execute("SELECT content FROM attachment_blobs WHERE id=?",(aid,)).fetchone()[0],b"hello")
                self.assertEqual(con.execute("SELECT COUNT(*) FROM attachments").fetchone()[0],1)

            url="/api/attachments/"+aid
            self.assertEqual(c.post(url+"/verify",headers=H,json={}).status_code,200)
            self.assertEqual(c.get("/api/attachments/quota").get_json()["used"],5)
            self.assertEqual(c.patch(url,headers=H,json={"retention_days":7}).status_code,200)
            from database.recovery import copy_database
            import sqlite3
            copy_database(tmp+"/db",tmp+"/backup")
            with closing(sqlite3.connect(tmp+"/backup")) as con:
                self.assertEqual(con.execute("SELECT content FROM attachment_blobs WHERE id=?",(aid,)).fetchone()[0],b"hello")
            with closing(db()) as con,con:
                con.execute("UPDATE attachment_blobs SET content=? WHERE id=?",(b"wrong",aid))
            self.assertEqual(c.post(url+"/verify",headers=H,json={}).status_code,409)
            with self.assertRaises(ValueError): copy_database(tmp+"/db",tmp+"/bad-backup")
            self.assertEqual(c.delete(url,headers=H,json={}).status_code,200)
            self.assertEqual(c.get("/api/attachments/quota").get_json()["used"],0)
            aid=upload("expiry.txt",b"hello").get_json()["id"]
            with closing(db()) as con,con:
                con.execute("UPDATE attachment_retention SET expires_at='2000-01-01' WHERE id=?",(aid,))
            self.assertEqual(c.post("/api/attachments/purge-expired",headers=H,json={}).get_json()["deleted"],1)


def test_scanner_timeout_and_abandoned_lease_recovery(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from subprocess import CompletedProcess, TimeoutExpired
    from threading import Event

    monkeypatch.setenv("VISION_DB", str(tmp_path / "scanner.db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP", "1")
    credentials = {"username": "admin", "password": "test-password-123"}
    with closing(db()) as con, con:
        con.execute(
            "INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
            (generate_password_hash(credentials["password"]),),
        )
        con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")

    client = app.test_client()
    interrupted_client = app.test_client()
    for session in (client, interrupted_client):
        assert session.post("/api/auth/login", headers=H, json=credentials).status_code == 200
    conversation = client.post("/api/conversations", headers=H, json={"title": "Scanner recovery"})
    assert conversation.status_code == 201
    upload = client.post(
        "/api/attachments",
        headers=H,
        data={
            "conversation_id": conversation.get_json()["id"],
            "file": (io.BytesIO(b"Scanner recovery fixture"), "fixture.txt"),
        },
    )
    assert upload.status_code == 201
    aid = upload.get_json()["id"]
    url = "/api/attachments/" + aid

    def scan(session):
        return session.post(url + "/scan", headers=H, json={"confirmed": True})

    clean = CompletedProcess([], 0, b"stdin: OK", b"")
    scanner = "backend.services.malware_scan.subprocess.run"
    with patch(scanner, return_value=clean):
        assert scan(client).status_code == 200
    assert client.post(url + "/inspect", headers=H, json={}).status_code == 200
    grant = client.post(url + "/authorize-analysis", headers=H, json={"confirm_reviewed_text": True})
    assert grant.status_code == 200

    with patch(scanner, side_effect=TimeoutExpired("clamscan", 90)):
        failed = scan(client)
    assert failed.status_code == 503
    assert failed.get_json()["verdict"] == "error"
    assert client.post(url + "/inspect", headers=H, json={}).status_code == 409
    with closing(db()) as con:
        assert not con.execute("SELECT 1 FROM attachment_analysis_grants WHERE attachment_id=?", (aid,)).fetchone()
        assert not con.execute("SELECT 1 FROM attachment_scan_leases WHERE attachment_id=?", (aid,)).fetchone()

    entered = Event()
    release = Event()

    def delayed_scan(_data):
        entered.set()
        assert release.wait(15)
        return "clean"

    with ThreadPoolExecutor(max_workers=1) as pool:
        with patch("backend.services.malware_scan.scan", side_effect=delayed_scan):
            pending = pool.submit(scan, interrupted_client)
            try:
                assert entered.wait(15)
                assert scan(client).status_code == 409
                with closing(db()) as con, con:
                    con.execute(
                        "UPDATE attachment_scan_leases SET expires_at='2000-01-01' WHERE attachment_id=?",
                        (aid,),
                    )
                with patch("backend.services.malware_scan.scan", return_value="blocked"):
                    replacement = scan(client)
                assert replacement.status_code == 200
                assert replacement.get_json()["verdict"] == "blocked"
            finally:
                release.set()
            assert pending.result(timeout=15).status_code == 409

    assert client.post(url + "/inspect", headers=H, json={}).status_code == 409
    with patch(scanner, return_value=clean):
        assert scan(client).get_json()["verdict"] == "clean"
    assert client.post(url + "/inspect", headers=H, json={}).status_code == 200
    assert client.post(
        url + "/authorize-analysis", headers=H, json={"confirm_reviewed_text": True}
    ).status_code == 200

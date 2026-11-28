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

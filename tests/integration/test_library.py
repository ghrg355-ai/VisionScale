import os,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db
H={"X-Vision-Request":"1"}
class LibraryTests(unittest.TestCase):
    def test_library(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            c=app.test_client()
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
            self.assertEqual(c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)
            cid=c.post("/api/conversations",json={"title":"Example"},headers=H).get_json()["id"]
            url="/api/conversations/"+cid
            self.assertEqual(c.patch(url+"/organization",json={"folder":"Work","tags":["alpha"]},headers=H).status_code,200)
            self.assertEqual(c.get("/api/conversation-library?q=alpha").get_json()["conversations"][0]["id"],cid)
            revision=c.get(url+"/revision").get_json()["revision"]
            self.assertEqual(c.patch(url+"/organization",json={"folder":"New","revision":revision},headers=H).status_code,200)
            self.assertEqual(c.patch(url+"/organization",json={"folder":"Stale","revision":revision},headers=H).status_code,409)
            self.assertEqual(c.get(url+"/export").status_code,200)
            self.assertEqual(c.patch(url+"/organization",json={"trash":True},headers=H).status_code,200)
            self.assertEqual(c.get("/api/conversations").get_json()["conversations"],[])
            self.assertEqual(c.get("/api/conversation-library?state=trash").get_json()["conversations"][0]["id"],cid)
            self.assertEqual(c.patch(url+"/organization",json={"trash":False},headers=H).status_code,200)
            self.assertEqual(c.get("/api/conversations").get_json()["conversations"][0]["id"],cid)
            self.assertIn(app.test_client().get(url+"/export").status_code,(401,403))

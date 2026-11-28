import os,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db
H={"X-Vision-Request":"1"}
class ConversationTests(unittest.TestCase):
    def test_fork_and_edit(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            c=app.test_client()
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
            self.assertEqual(c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)
            cid=c.post("/api/conversations",json={"title":"Original"},headers=H).get_json()["id"]
            with closing(db()) as con, con:
                con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms) VALUES ('r','Hello','Answer','Communication','test','ok',1)")
                con.execute("INSERT INTO conversation_messages VALUES (?, 'r')",(cid,))
            url="/api/conversations/"+cid
            self.assertEqual(len(c.get(url+"/records").get_json()["messages"]),2)
            self.assertIn(app.test_client().get(url+"/records").status_code,(401,403))
            for action in ("branch","edit","regenerate"):
                d=c.post(url+"/fork",json={"action":action,"request_id":"r","prompt":"Changed"},headers=H)
                self.assertEqual(d.status_code,201)
                new=d.get_json()["id"]
                self.assertNotEqual(new,cid)
                self.assertEqual(len(c.get("/api/conversations/"+new+"/messages").get_json()["messages"]),1 if action=="branch" else 0)
                if action!="branch": self.assertEqual(d.get_json()["job"]["prompt"],"Changed" if action=="edit" else "Hello")
            self.assertEqual(len(c.get(url+"/versions").get_json()["versions"]),3)
            self.assertEqual(c.get(url+"/messages").get_json()["messages"][0]["prompt"],"Hello")
            self.assertEqual(c.post(url+"/fork",json={"action":"edit","request_id":"r","prompt":"Learn Python"},headers=H).status_code,400)

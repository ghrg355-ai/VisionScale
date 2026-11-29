import os,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db
H={"X-Vision-Request":"1"}
class OwnershipTests(unittest.TestCase):
    def test_owned_conversation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            with closing(db()) as con, con:
                for name in ("alice",):
                    con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES (?,?,'admin')",(name,generate_password_hash("test-password-123")))
            a,b=app.test_client(),app.test_client()
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES (\'bobby\',?,\'user\')",(generate_password_hash("test-password-123"),))
            for c,name in ((a,"alice"),(b,"bobby")):
                self.assertEqual(c.post("/api/auth/login",json={"username":name,"password":"test-password-123"},headers=H).status_code,200)
            cid=a.post("/api/conversations",json={"title":"Private Alice"},headers=H).get_json()["id"]
            self.assertEqual(a.get("/api/conversations/"+cid+"/messages").status_code,200)
            for suffix in ("messages","records","versions","export","memory","revision"):
                self.assertEqual(b.get("/api/conversations/"+cid+"/"+suffix).status_code,403)
            self.assertEqual(b.get("/api/conversations").status_code,403)
            self.assertEqual(b.get("/api/conversation-library").status_code,403)
            self.assertEqual(b.post("/api/messaging/jobs",json={"conversation_id":cid,"client_id":"1234567890123456","prompt":"Hello"},headers=H).status_code,403)

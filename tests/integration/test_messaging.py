import os, tempfile, unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app, db
H={"X-Vision-Request":"1"}
class MessagingTests(unittest.TestCase):
    def test_queue(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            c=app.test_client()
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
            self.assertEqual(c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)
            cid=c.post("/api/conversations",json={"title":"Messaging"},headers=H).get_json()["id"]
            d={"conversation_id":cid,"client_id":"client-message-123456","prompt":"Hello"}
            p="/api/messaging/jobs"
            first=c.post(p,json=d,headers=H)
            self.assertEqual(first.status_code,202)
            job=first.get_json()["job"]
            self.assertEqual(c.post(p,json=d,headers=H).get_json()["job"]["id"],job["id"])
            self.assertEqual(c.post(p,json={**d,"prompt":"Changed"},headers=H).status_code,409)
            self.assertEqual(c.post(p,json={**d,"prompt":"Learn Python"},headers=H).status_code,409)
            url=p+"/"+job["id"]
            stream=c.get(url+"/events",buffered=False)
            self.assertIn(b"message_status",next(iter(stream.response)))
            stream.close()
            self.assertEqual(c.get(p+"?conversation_id="+cid).get_json()["jobs"][0]["id"],job["id"])
            self.assertEqual(c.post(url+"/process",json={},headers=H).status_code,200)
            self.assertEqual(c.post(url+"/process",json={},headers=H).status_code,409)
            self.assertIn(app.test_client().get(url).status_code,(401,403))

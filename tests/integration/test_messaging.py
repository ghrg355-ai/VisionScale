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

    def test_worker_recovery_retry_and_scope(self):
        from workers.messaging_worker import tick
        from backend.services.messaging_service import recover
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            c=app.test_client()
            with closing(db()) as con, con:
                for name in ("admin","other"):
                    con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES (?,?,?)",(name,generate_password_hash("test-password-123"),"admin" if name=="admin" else "user"))
            def login(client,name):
                self.assertEqual(client.post("/api/auth/login",json={"username":name,"password":"test-password-123"},headers=H).status_code,200)
            login(c,"admin")
            cid=c.post("/api/conversations",json={"title":"Worker"},headers=H).get_json()["id"]
            p="/api/messaging/jobs"
            job=c.post(p,json={"conversation_id":cid,"client_id":"worker-message-123456","prompt":"Hello"},headers=H).get_json()["job"]
            url=p+"/"+job["id"]
            other=app.test_client()
            self.assertEqual(other.post("/api/auth/login",json={"username":"other","password":"test-password-123"},headers=H).status_code,401)
            from security.authentication import digest
            with closing(db()) as con, con:
                uid=con.execute("SELECT id FROM auth_accounts WHERE username='other'").fetchone()[0]
                con.execute("INSERT INTO auth_sessions VALUES (?,?,9999999999)",(digest("legacy-message-token"),uid))
            other.set_cookie("vision_session","legacy-message-token")
            self.assertEqual(other.get(url).status_code,401)
            self.assertEqual(other.get(url+"/events").status_code,401)
            with patch("workers.messaging_worker.process_chat",return_value=({"error":"Paused"},503)):
                self.assertTrue(tick())
            self.assertEqual(c.get(url).get_json()["job"]["status"],"failed")
            self.assertEqual(c.post(url+"/retry",json={},headers=H).status_code,202)
            with closing(db()) as con, con:
                con.execute("UPDATE messaging_jobs SET status='processing',updated_at=datetime('now','-11 minutes') WHERE id=?",(job["id"],))
            recover(db)
            self.assertEqual(c.get(url).get_json()["job"]["status"],"uncertain")
            self.assertEqual(c.post(url+"/retry",json={},headers=H).status_code,409)
            self.assertFalse(tick())

    def test_sse_session_revocation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            c=app.test_client()
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
            self.assertEqual(c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)
            cid=c.post("/api/conversations",json={"title":"Revocation"},headers=H).get_json()["id"]
            job=c.post("/api/messaging/jobs",json={"conversation_id":cid,"client_id":"revocation-123456789","prompt":"Hello"},headers=H).get_json()["job"]
            url="/api/messaging/jobs/"+job["id"]+"/events"
            stream=c.get(url,buffered=False)
            try:
                iterator=iter(stream.response)
                self.assertIn(b"message_status",next(iterator))
                with closing(db()) as con, con:
                    con.execute("DELETE FROM auth_sessions")
                self.assertRaises(StopIteration,next,iterator)
            finally:
                stream.close()
            self.assertIn(c.get(url).status_code,(401,403))

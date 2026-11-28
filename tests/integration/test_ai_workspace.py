import os,tempfile,unittest,json
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db,process_chat
H={"X-Vision-Request":"1"}
class WorkspaceTests(unittest.TestCase):
    def test_proposal_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1","VISION_AI_SERVICE_TOKEN":"x"*40}):
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
                con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
            c=app.test_client()
            self.assertEqual(c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)
            cid=c.post("/api/conversations",json={"title":"Workspace"},headers=H).get_json()["id"]
            c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"diagnostics":True}},headers=H)
            from security.admin_hierarchy import auto_proposal
            with closing(db()) as con, con:
                con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms) VALUES ('test-rid','Check',?,'Communication','test','ok',1)",(json.dumps({"capability":"diagnostics","instruction":"Check database"}),))
                con.execute("INSERT INTO conversation_messages VALUES (?,'test-rid')",(cid,))
                auto_proposal(con,cid,1,"test-rid",json.dumps({"capability":"diagnostics","instruction":"Check database"}))
            p="/api/administration/conversation-proposals/"+cid
            aid=c.get(p).get_json()["proposals"][0]["id"]
            self.assertEqual(c.patch("/api/administration/approvals/"+str(aid),json={"status":"approved"},headers=H).status_code,200)
            token=c.post("/api/administration/service-token/rotate",json={},headers=H).get_json()["token"]
            url="/api/internal/ai/execute/"+str(aid)
            self.assertEqual(c.post(url,json={},headers={**H,"Authorization":"Bearer "+"x"*40}).status_code,401)
            self.assertEqual(c.post(url,json={},headers={**H,"Authorization":"Bearer "+token}).status_code,200)
            self.assertTrue(json.loads(c.get(p).get_json()["proposals"][0]["result"])["database_ok"])
            # The private worker uses the same atomic executor, without a browser token.
            second=c.post("/api/administration/approvals",json={"capability":"diagnostics","instruction":"Worker check"},headers=H).get_json()["id"]
            self.assertEqual(c.patch("/api/administration/approvals/"+str(second),json={"status":"approved"},headers=H).status_code,200)
            from security.admin_hierarchy import dispatch_approved
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes=list(pool.map(lambda _: dispatch_approved(db),range(2)))
            self.assertEqual(sorted(outcomes),[False,True])
            with closing(db()) as con:
                self.assertEqual(con.execute("SELECT COUNT(*) FROM ai_admin_execution WHERE approval_id=?",(second,)).fetchone()[0],1)
            self.assertEqual(c.post(url,json={},headers={}).status_code,403)
            with closing(db()) as con:
                self.assertTrue(con.execute("SELECT 1 FROM ai_admin_audit WHERE actor='request_boundary' AND event='request_denied'").fetchone())
            # Hold the write transaction while rotating; old-token execution must
            # observe the new digest after acquiring the lock.
            import hashlib,time,threading
            third=c.post("/api/administration/approvals",json={"capability":"diagnostics","instruction":"Rotation check"},headers=H).get_json()["id"]
            c.patch("/api/administration/approvals/"+str(third),json={"status":"approved"},headers=H)
            started=threading.Event()
            def attempt():
                started.set()
                return app.test_client().post("/api/internal/ai/execute/"+str(third),json={},headers={**H,"Authorization":"Bearer "+token}).status_code
            with ThreadPoolExecutor(max_workers=1) as pool:
                with closing(db()) as con, con:
                    con.execute("BEGIN IMMEDIATE")
                    con.execute("UPDATE ai_service_credentials SET digest=?,expires=? WHERE id=1",(hashlib.sha256(b"replacement-token").hexdigest(),int(time.time())+3600))
                    future=pool.submit(attempt)
                    self.assertTrue(started.wait(2))
                self.assertEqual(future.result(timeout=10),401)
            with closing(db()) as con:
                self.assertFalse(con.execute("SELECT 1 FROM ai_admin_execution WHERE approval_id=?",(third,)).fetchone())

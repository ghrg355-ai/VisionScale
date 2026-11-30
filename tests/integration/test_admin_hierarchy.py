import os,tempfile,unittest,sqlite3
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db
H={"X-Vision-Request":"1"}
class HierarchyTests(unittest.TestCase):
    def test_authority(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
                with self.assertRaises(sqlite3.IntegrityError):
                    con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('other','unused','admin')")
            c=app.test_client()
            self.assertEqual(c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)
            self.assertFalse(c.get("/api/administration/hierarchy").get_json()["ai_admin"]["enabled"])
            self.assertEqual(c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"research":True}},headers=H).status_code,200)
            aid=c.post("/api/administration/approvals",json={"capability":"research","instruction":"Draft research"},headers=H).get_json()["id"]
            self.assertFalse(c.patch("/api/administration/approvals/"+str(aid),json={"status":"approved"},headers=H).get_json()["executed"])
            self.assertEqual(len(c.get("/api/administration/audit").get_json()["events"]),3)
            with patch.dict(os.environ,{"VISION_AI_SERVICE_TOKEN":"x"*40}):
                self.assertEqual(c.post("/api/internal/ai/proposals",json={"capability":"research","instruction":"test"},headers=H).status_code,401)
                self.assertEqual(c.post("/api/internal/ai/proposals",json={"capability":"research","instruction":"test"},headers={**H,"Authorization":"Bearer "+"x"*40}).status_code,201)
                self.assertEqual(c.post("/api/internal/ai/execute/"+str(aid),headers={**H,"Authorization":"Bearer "+"x"*40},json={}).status_code,409)
                c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"diagnostics":True}},headers=H)
                did=c.post("/api/administration/approvals",json={"capability":"diagnostics","instruction":"Check database"},headers=H).get_json()["id"]
                c.patch("/api/administration/approvals/"+str(did),json={"status":"approved"},headers=H)
                url="/api/internal/ai/execute/"+str(did)
                sh={**H,"Authorization":"Bearer "+"x"*40}
                self.assertEqual(c.post(url,json={},headers=sh).status_code,200)
                self.assertEqual(c.post(url,json={},headers=sh).status_code,409)
                with patch.dict(os.environ,{"VISION_AI_SERVICE_EXPIRY":"1"}):
                    self.assertEqual(c.post(url,json={},headers=sh).status_code,401)
                token=c.post("/api/administration/service-token/rotate",json={},headers=H).get_json()["token"]
                self.assertEqual(c.post(url,json={},headers=sh).status_code,401)
                self.assertEqual(c.post(url,json={},headers={**H,"Authorization":"Bearer "+token}).status_code,409)

    def test_disable_reenable_requires_fresh_approval(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1","VISION_AI_SERVICE_TOKEN":"x"*40,"VISION_AI_SERVICE_EXPIRY":""}):
            from security.admin_bootstrap import bootstrap_main_admin
            with closing(db()) as con:
                bootstrap_main_admin(con,generate_password_hash("test-password-123"))
            c=app.test_client()
            self.assertEqual(c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)
            for enabled in (True,):
                self.assertEqual(c.patch("/api/administration/ai",json={"enabled":enabled,"permissions":{"diagnostics":True}},headers=H).status_code,200)
            aid=c.post("/api/administration/approvals",json={"capability":"diagnostics","instruction":"Check database"},headers=H).get_json()["id"]
            self.assertEqual(c.patch("/api/administration/approvals/"+str(aid),json={"status":"approved"},headers=H).status_code,200)
            for enabled in (False,True):
                self.assertEqual(c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"diagnostics":enabled}},headers=H).status_code,200)
            self.assertEqual(c.post("/api/internal/ai/execute/"+str(aid),headers={**H,"Authorization":"Bearer "+"x"*40},json={}).status_code,409)
            with closing(db()) as con:
                self.assertEqual(con.execute("SELECT status FROM ai_admin_approvals WHERE id=?",(aid,)).fetchone()[0],"rejected")
                self.assertFalse(con.execute("SELECT 1 FROM ai_admin_execution WHERE approval_id=?",(aid,)).fetchone())

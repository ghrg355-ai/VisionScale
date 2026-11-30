import os, tempfile, unittest
from unittest.mock import patch
from contextlib import closing
from werkzeug.security import generate_password_hash
from app import app, db
from private_ai.mathematics.mathematical_intelligence import calculate
from private_ai.reasoning.reasoning_intelligence import infer
from automation.workflows.workflow_intelligence import validate
H={"X-Vision-Request":"1"}
class SystemTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{"VISION_DB":self.tmp.name+"/test.db","VISION_LOCAL_HTTP":"1","VISION_ALLOW_REGISTRATION":"1"})
        self.env.start()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.env.stop)
        app.config["TESTING"]=True
        self.client=app.test_client()
        with closing(db()) as con, con:
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
    def login(self,user="admin"):
        return self.client.post("/api/auth/login",json={"username":user,"password":"test-password-123"},headers=H)
    def test_database(self):
        with closing(db()) as con:
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(),[])
    def test_anonymous(self):
        self.assertEqual(self.client.get("/api/departments").status_code,401)
    def test_user_isolation(self):
        self.assertEqual(self.client.post("/api/auth/register",json={"username":"student","password":"test-password-123","role":"admin"},headers=H).status_code,404)
        with closing(db()) as con, con:
            uid=con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('student',?,'user')",(generate_password_hash("test-password-123"),)).lastrowid
            from security.authentication import digest
            con.execute("INSERT INTO auth_sessions VALUES (?,?,9999999999)",(digest("legacy-test-token"),uid))
        self.assertEqual(self.login("student").status_code,401)
        self.client.set_cookie("vision_session","legacy-test-token")
        for path in ("/api/departments","/api/security/status","/api/media/jobs","/api/ai/messages"):
            self.assertEqual(self.client.get(path).status_code,401,path)
    def test_admin_reads(self):
        self.assertEqual(self.login().status_code,200)
        for path in ("/","/api/departments","/api/ai/control","/api/ai/messages","/api/conversations","/api/ai/memory","/api/knowledge","/api/research","/api/math","/api/reasoning","/api/plans","/api/decisions","/api/automations","/api/agents","/api/tools","/api/workflows","/api/learning","/api/corrections","/api/improvements","/api/media/jobs","/api/security/status"):
            self.assertEqual(self.client.get(path).status_code,200,path)
    def test_csrf(self):
        self.login()
        self.assertEqual(self.client.post("/api/auth/logout",json={}).status_code,403)
        self.assertEqual(self.client.post("/api/auth/logout",json={},headers={**H,"Sec-Fetch-Site":"cross-site"}).status_code,403)
    def test_logout(self):
        self.login()
        self.assertEqual(self.client.post("/api/auth/logout",json={},headers=H).status_code,200)
        self.assertEqual(self.client.get("/api/auth/me").status_code,401)
    def test_headers(self):
        response=self.client.get("/login")
        self.assertIn("nonce-",response.headers["Content-Security-Policy"])
        self.assertEqual(response.headers["X-Frame-Options"],"DENY")
    def test_rate_limit(self):
        with patch("security.security_controller.time.time",return_value=1800000000):
            for _ in range(10): self.assertEqual(self.client.post("/api/auth/login",json={},headers=H).status_code,401)
            self.assertEqual(self.client.post("/api/auth/login",json={},headers=H).status_code,429)
        with patch("security.security_controller.time.time",return_value=1800000060):
            self.assertEqual(self.client.post("/api/auth/login",json={},headers=H).status_code,401)
    def test_math(self):
        self.assertEqual(calculate("2+3","simplify"),"5")
        with self.assertRaises(ValueError): calculate("__import__('os')","simplify")
    def test_reasoning(self):
        result=infer({"premises":["a"],"rules":[{"if":["a"],"then":"b"}],"goal":"b"})
        self.assertEqual(result["goal_status"],"supported")
    def test_workflow_cycle(self):
        with self.assertRaises(ValueError): validate({"name":"cycle","steps":[{"id":"a","tool":"math","depends_on":["a"]}]})
    def test_assistant_workspace(self):
        self.assertEqual(self.client.get("/assistant").status_code,401)
        self.assertEqual(self.login().status_code,200)
        self.assertEqual(self.client.get("/assistant").status_code,200)
        cid=self.client.post("/api/conversations",json={"title":"Test chat"},headers=H).json["id"]
        response=self.client.post("/api/assistant/requests",json={"conversation_id":cid,"kind":"update","instruction":"Review math tests"},headers=H)
        self.assertEqual(response.status_code,201)
        self.assertFalse(response.json["execution_enabled"])
        rid=response.json["id"]
        self.assertEqual(self.client.patch("/api/assistant/requests/"+str(rid),json={"action":"reviewed"},headers=H).status_code,200)
        self.assertEqual(self.client.patch("/api/assistant/requests/"+str(rid),json={"action":"reviewed"},headers=H).status_code,404)
    def test_assistant_pins(self):
        self.assertEqual(self.login().status_code,200)
        cid=self.client.post("/api/conversations",json={"title":"Pin test"},headers=H).json["id"]
        self.assertEqual(self.client.patch("/api/assistant/pins",json={"conversation_id":cid,"pinned":True},headers=H).status_code,200)
        self.assertIn(cid,self.client.get("/api/assistant/pins").json["pins"])
        self.assertEqual(self.client.patch("/api/assistant/pins",json={"conversation_id":cid,"pinned":False},headers=H).status_code,200)
        self.assertNotIn(cid,self.client.get("/api/assistant/pins").json["pins"])
    def test_intent_confirmation(self):
        from private_ai.communication.conversational_intelligence import interpret
        self.assertEqual(interpret("Please improve your reasoning")["intent"],"update")
        self.assertEqual(interpret("Explain how to update software")["intent"],"chat")
        self.assertEqual(self.login().status_code,200)
        cid=self.client.post("/api/conversations",json={"title":"Intent test"},headers=H).json["id"]
        d=self.client.post("/api/assistant/interpret",json={"conversation_id":cid,"prompt":"Learn Python"},headers=H).json
        self.assertTrue(d["confirmation_required"])
        token=d["confirmation_token"]
        self.assertEqual(self.client.post("/api/assistant/confirm",json={"token":token},headers=H).status_code,400)
        response=self.client.post("/api/assistant/confirm",json={"token":token,"confirmed":True},headers=H)
        self.assertEqual(response.status_code,201)
        self.assertFalse(response.json["execution_enabled"])
        self.assertEqual(self.client.post("/api/assistant/confirm",json={"token":token,"confirmed":True},headers=H).status_code,404)
if __name__=="__main__": unittest.main()

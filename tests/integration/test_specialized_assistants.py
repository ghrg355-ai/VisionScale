import os,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db
H={"X-Vision-Request":"1"}
class RegistryTests(unittest.TestCase):
    def test_registry(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            c=app.test_client()
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
                con.execute("UPDATE departments SET enabled=1 WHERE name='Programming'")
            self.assertEqual(c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)
            url="/api/specialized-assistants"
            self.assertEqual(len(c.get(url).get_json()["assistants"]),12)
            self.assertEqual(c.put(url+"/selection",json={"id":"programming"},headers=H).status_code,409)
            self.assertEqual(c.patch(url+"/programming",json={"model":"local:test","enabled":True},headers=H).status_code,200)
            self.assertEqual(c.put(url+"/selection",json={"id":"programming"},headers=H).status_code,200)
            self.assertEqual(c.get(url).get_json()["selected"],"programming")
            self.assertIn(app.test_client().get(url).status_code,(401,403))

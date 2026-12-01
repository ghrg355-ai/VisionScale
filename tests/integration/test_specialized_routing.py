import os,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
from app import app,db,process_chat
from backend.repositories.message_repository import enqueue
from private_ai.core.central_intelligence import dispatch

class RoutingTests(unittest.TestCase):
    def test_snapshot_and_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db"}):
            with closing(db()) as con, con:
                con.execute("INSERT INTO auth_accounts(id,username,password_hash,role) VALUES (1,'admin','unused','admin')")
                from security.private_scope import bind_legacy_main_admin
                bind_legacy_main_admin(con)
                con.execute("INSERT INTO conversations(id,title) VALUES ('c','Test')")
                con.execute("UPDATE specialized_assistants SET enabled=1,model='test:model' WHERE id='programming'")
                con.execute("UPDATE departments SET enabled=1 WHERE name='Programming'")
                con.execute("INSERT INTO assistant_selection VALUES (1,'programming')")
                job=enqueue(con,1,'c','client','Hello')
                con.execute("UPDATE specialized_assistants SET model='changed' WHERE id='programming'")
                self.assertEqual(con.execute("SELECT model FROM job_assistant_config WHERE job_id=?",(job['id'],)).fetchone()[0],'test:model')
                self.assertEqual(con.execute("SELECT status FROM messaging_jobs WHERE id=?",(job['id'],)).fetchone()[0],"cancelled")
                fresh=enqueue(con,1,'c','fresh-client','Hello')
                con.execute("UPDATE messaging_jobs SET status='processing' WHERE id=?",(fresh['id'],))
            calls=[]
            def model(prompt,name):
                calls.append((prompt,name))
                return {"status":"ok","message":"Answer"}
            with app.app_context():
                rejected=process_chat("Hello","c",model,job_scope=(1,job['id']))
                self.assertEqual(rejected[1],409)
                self.assertEqual(calls,[])
                response=process_chat("Hello","c",model,job_scope=(1,fresh['id']))
                self.assertEqual(response.get_json()["department"],"Programming")
                self.assertEqual(calls[0][1],"changed")
    def test_disabled(self):
        self.assertEqual(dispatch("Hello",set(),lambda p:None,department="Programming")["status"],"department_disabled")

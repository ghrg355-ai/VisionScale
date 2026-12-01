import io, unittest
from unittest.mock import patch
from private_ai.communication.token_streamer import stream_response

class StreamingTests(unittest.TestCase):
    def test_chunks(self):
        chunks=[]
        body=b'{"response":"Hello","done":false}\n{"response":" world","done":true}\n'
        with patch("urllib.request.urlopen",return_value=io.BytesIO(body)):
            result=stream_response("Hi","test",lambda text: chunks.append(text) or True)
        self.assertEqual(chunks,["Hello","Hello world"])
        self.assertEqual(result,{"status":"ok","message":"Hello world"})

    def test_interrupted(self):
        with patch("urllib.request.urlopen",return_value=io.BytesIO(b'{"response":"partial"}\n')):
            self.assertEqual(stream_response("Hi","test",lambda text: True),{"status":"error","message":"partial"})

    def test_cancel(self):
        with patch("urllib.request.urlopen",return_value=io.BytesIO(b'{"response":"first"}\n{"response":"second","done":true}\n')):
            self.assertEqual(stream_response("Hi","test",lambda text: False),{"status":"error","message":"first"})

    def test_atomic_completion_and_cancel(self):
        import os, tempfile
        from contextlib import closing
        from werkzeug.security import generate_password_hash
        from app import app, db, process_chat
        from backend.repositories.message_repository import enqueue
        from backend.services.streaming_service import checkpoint
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db"}), app.app_context():
            cid="a"*32
            with closing(db()) as con, con:
                account=con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),)).lastrowid
                from security.private_scope import bind_legacy_main_admin
                bind_legacy_main_admin(con)
                con.execute("INSERT INTO conversations(id,title) VALUES (?,?)",(cid,"Streaming"))
                con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
                job=enqueue(con,account,cid,"client-atomic-123456","Hello")["id"]
                con.execute("UPDATE messaging_jobs SET status='processing' WHERE id=?",(job,))
            self.assertTrue(checkpoint(db,account,job,"partial"))
            result=process_chat("Hello",cid,lambda p,m: {"status":"ok","message":"final"},job_scope=(account,job))
            rid=result.get_json()["request_id"]
            with closing(db()) as con, con:
                self.assertEqual(con.execute("SELECT status,response,request_id FROM messaging_jobs WHERE id=?",(job,)).fetchone(),("completed","final",rid))
                self.assertEqual(con.execute("SELECT COUNT(*) FROM conversation_messages WHERE request_id=?",(rid,)).fetchone()[0],1)
                job2=enqueue(con,account,cid,"client-cancel-123456","Hello")["id"]
                con.execute("UPDATE messaging_jobs SET status='cancelled',response='partial' WHERE id=?",(job2,))
            self.assertFalse(checkpoint(db,account,job2,"late"))
            self.assertEqual(process_chat("Hello",cid,lambda p,m: {"status":"ok","message":"late"},job_scope=(account,job2))[1],409)
            with closing(db()) as con:
                self.assertEqual(con.execute("SELECT COUNT(*) FROM communications").fetchone()[0],1)

    def test_finalization_rollback(self):
        import os, tempfile, sqlite3
        from contextlib import closing
        from werkzeug.security import generate_password_hash
        from app import app, db, process_chat
        from backend.repositories.message_repository import enqueue
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db"}), app.app_context():
            cid="b"*32
            with closing(db()) as con, con:
                account=con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),)).lastrowid
                from security.private_scope import bind_legacy_main_admin
                bind_legacy_main_admin(con)
                con.execute("INSERT INTO conversations(id,title) VALUES (?,?)",(cid,"Rollback"))
                con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
                job=enqueue(con,account,cid,"rollback-client-123456","Hello")["id"]
                con.execute("UPDATE messaging_jobs SET status='processing',response='partial' WHERE id=?",(job,))
                before=[con.execute("SELECT COUNT(*) FROM "+table).fetchone()[0] for table in ("history","communications","conversation_messages")]
                con.execute("CREATE TRIGGER test_abort_finish BEFORE UPDATE OF request_id ON messaging_jobs BEGIN SELECT RAISE(ABORT,'injected failure'); END")
            with self.assertRaises(sqlite3.IntegrityError):
                process_chat("Hello",cid,lambda p,m: {"status":"ok","message":"final"},job_scope=(account,job))
            with closing(db()) as con:
                self.assertEqual([con.execute("SELECT COUNT(*) FROM "+table).fetchone()[0] for table in ("history","communications","conversation_messages")],before)
                self.assertEqual(con.execute("SELECT status,response,request_id FROM messaging_jobs WHERE id=?",(job,)).fetchone(),("processing","partial",None))
                self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(),[])

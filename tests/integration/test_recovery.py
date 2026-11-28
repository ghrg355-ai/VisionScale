import os, tempfile, unittest, sqlite3
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from app import app, db
from database.recovery import copy_database,verify

class RecoveryTests(unittest.TestCase):
    def test_backup_restore(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/source.db","VISION_OFFLINE_RESTORE":"1"}):
            src=Path(tmp)/"source.db"
            backup=Path(tmp)/"backup.db"
            restored=Path(tmp)/"restored.db"
            with closing(db()) as con, con:
                con.execute("INSERT INTO conversations(id,title) VALUES ('test','Recovery')")
            copy_database(src,backup)
            copy_database(backup,restored,restore=True)
            self.assertEqual(backup.stat().st_mode & 0o777,0o600)
            with closing(sqlite3.connect(restored)) as con:
                verify(con)
                self.assertEqual(con.execute("SELECT title FROM conversations").fetchone()[0],"Recovery")
            with self.assertRaises(FileExistsError): copy_database(src,backup)
    def test_privileged_routes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db"}):
            c=app.test_client()
            self.assertIn(c.get("/api/database/integrity").status_code,(401,403))
            self.assertIn(c.get("/api/conversations/test/revision").status_code,(401,403))

import sqlite3, tempfile, unittest
from pathlib import Path
from contextlib import closing
from database.migration_manager import migrate

class MigrationTests(unittest.TestCase):
    def test_legacy_backfill_and_repeat(self):
        with closing(sqlite3.connect(":memory:")) as con:
            con.execute("PRAGMA foreign_keys=ON")
            con.executescript("""
            CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY);
            CREATE TABLE conversations(id TEXT PRIMARY KEY,title TEXT,created_at TEXT,archived INTEGER DEFAULT 0);
            CREATE TABLE communications(request_id TEXT PRIMARY KEY,prompt TEXT,response TEXT,created_at TEXT,status TEXT);
            CREATE TABLE conversation_messages(conversation_id TEXT REFERENCES conversations(id),request_id TEXT UNIQUE REFERENCES communications(request_id));
            INSERT INTO conversations VALUES ('old','Legacy','2026-01-01',0);
            INSERT INTO communications VALUES ('r','Question','Answer','2026-01-01','ok');
            INSERT INTO conversation_messages VALUES ('old','r');
            """)
            migrate(con)
            migrate(con)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0],15)
            self.assertEqual(con.execute("SELECT role,content FROM conversation_message_details ORDER BY role").fetchall(),[("assistant","Answer"),("user","Question")])
            with con:
                con.execute("INSERT INTO conversations VALUES ('new','New','2026-01-02',0)")
                con.execute("INSERT INTO communications VALUES ('r2','Q2','A2','2026-01-02','ok')")
                con.execute("INSERT INTO conversation_messages VALUES ('new','r2')")
            self.assertEqual(con.execute("SELECT COUNT(*) FROM message_records").fetchone()[0],4)
            self.assertEqual(con.execute("SELECT revision FROM conversation_metadata WHERE conversation_id='new'").fetchone()[0],2)
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(),[])
            with self.assertRaises(sqlite3.IntegrityError), con:
                con.execute("INSERT INTO message_records VALUES ('bad','missing','user','2026-01-01')")

    def test_rollback_and_checksum(self):
        with tempfile.TemporaryDirectory() as tmp, closing(sqlite3.connect(":memory:")) as con:
            root=Path(tmp)
            first=root/"001_first.sql"
            first.write_text("CREATE TABLE sample(id INTEGER);")
            migrate(con,root)
            second=root/"002_fail.sql"
            second.write_text("CREATE TABLE incomplete(id INTEGER);\nINSERT INTO missing VALUES (1);")
            with self.assertRaises(sqlite3.OperationalError):
                migrate(con,root)
            self.assertIsNone(con.execute("SELECT name FROM sqlite_master WHERE name='incomplete'").fetchone())
            self.assertEqual(con.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0],1)
            second.unlink()
            first.write_text("CREATE TABLE changed(id INTEGER);")
            with self.assertRaises(RuntimeError):
                migrate(con,root)

    def test_application_connection(self):
        import os
        from unittest.mock import patch
        from app import db
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db"}), closing(db()) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0],15)
            self.assertEqual(con.execute("PRAGMA foreign_keys").fetchone()[0],1)

    def test_concurrent_initialization(self):
        import os
        from concurrent.futures import ThreadPoolExecutor
        from unittest.mock import patch
        from app import db
        def open_db(_):
            with closing(db()) as con:
                return con.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db"}):
            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertEqual(list(pool.map(open_db,range(8))),[15]*8)

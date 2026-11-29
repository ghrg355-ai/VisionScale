"""SQLite preview storage prototype. Owner must come from trusted session context."""
import sqlite3
import time
import uuid
from contextlib import closing

MAX_ITEM = 8 * 1024 * 1024
MAX_OWNER = 32 * 1024 * 1024
MAX_TOTAL = 256 * 1024 * 1024
TTL = 3600

class PreviewStorage:
    def __init__(self, database):
        self.database = database
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS media_previews (id TEXT PRIMARY KEY, owner TEXT NOT NULL, mime TEXT NOT NULL, data BLOB NOT NULL, expires REAL NOT NULL)")
            db.execute("CREATE INDEX IF NOT EXISTS media_preview_owner ON media_previews(owner)")
            db.execute("CREATE INDEX IF NOT EXISTS media_preview_expiry ON media_previews(expires)")

    def connect(self):
        return sqlite3.connect(self.database, timeout=10)

    @staticmethod
    def check_owner(owner):
        if not isinstance(owner, str) or not owner or len(owner) > 256:
            raise ValueError("Invalid owner")

    def put(self, owner, mime, data):
        self.check_owner(owner)
        if mime not in ("image/jpeg", "video/mp4") or not isinstance(data, bytes) or not 0 < len(data) <= MAX_ITEM:
            raise ValueError("Invalid preview")
        now = time.time()
        key = uuid.uuid4().hex
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM media_previews WHERE expires <= ?", (now,))
            used = db.execute("SELECT COALESCE(SUM(length(data)),0) FROM media_previews WHERE owner=?", (owner,)).fetchone()[0]
            total = db.execute("SELECT COALESCE(SUM(length(data)),0) FROM media_previews").fetchone()[0]
            if used + len(data) > MAX_OWNER or total + len(data) > MAX_TOTAL:
                raise ValueError("Preview quota exceeded")
            db.execute("INSERT INTO media_previews VALUES (?,?,?,?,?)", (key,owner,mime,data,now+TTL))
        return key

    def get(self, owner, key):
        self.check_owner(owner)
        with closing(self.connect()) as db:
            row = db.execute("SELECT mime,data FROM media_previews WHERE id=? AND owner=? AND expires>?", (key,owner,time.time())).fetchone()
        if row is None:
            raise LookupError("Preview not found")
        return row

    def cleanup(self):
        with closing(self.connect()) as db, db:
            return db.execute("DELETE FROM media_previews WHERE expires<=?", (time.time(),)).rowcount

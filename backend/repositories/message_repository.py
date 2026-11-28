"""Persistent account-scoped messaging queue."""
import secrets
def schema(con):
    con.execute("""CREATE TABLE IF NOT EXISTS messaging_jobs (
        id TEXT PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES auth_accounts(id),
        conversation_id TEXT NOT NULL REFERENCES conversations(id), client_id TEXT NOT NULL,
        prompt TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued',
        attempts INTEGER NOT NULL DEFAULT 0, response TEXT, request_id TEXT REFERENCES communications(request_id),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(account_id,client_id))""")
    con.execute("CREATE INDEX IF NOT EXISTS messaging_scope ON messaging_jobs(account_id,conversation_id,created_at)")
def read(con,account,job):
    con.row_factory=__import__("sqlite3").Row
    row=con.execute("SELECT * FROM messaging_jobs WHERE account_id=? AND id=?",(account,job)).fetchone()
    return dict(row) if row else None
def enqueue(con,account,cid,client,prompt):
    con.execute("INSERT OR IGNORE INTO messaging_jobs(id,account_id,conversation_id,client_id,prompt) VALUES (?,?,?,?,?)",(secrets.token_hex(16),account,cid,client,prompt))
    job=con.execute("SELECT id FROM messaging_jobs WHERE account_id=? AND client_id=?",(account,client)).fetchone()[0]
    return read(con,account,job)

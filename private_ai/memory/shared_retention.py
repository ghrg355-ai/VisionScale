"""Owner-scoped AI context retention, independent of preserved conversation records."""
from private_ai.personalities.registry import resolve
from private_ai.personalities.workspace import cutoff

def schema(con):
    con.execute("""CREATE TABLE IF NOT EXISTS shared_context_floor(
        account INTEGER PRIMARY KEY REFERENCES auth_accounts(id), cutoff INTEGER NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS shared_context_exclusions(
        request_id TEXT PRIMARY KEY REFERENCES communications(request_id) ON DELETE CASCADE)""")

def effective_cutoff(con,account):
    row=con.execute("SELECT cutoff FROM shared_context_floor WHERE account=?",(account,)).fetchone()
    return max(cutoff(con,account),row[0] if row else 0)

def remember_cutoff(con,account):
    value=effective_cutoff(con,account)
    con.execute("""INSERT INTO shared_context_floor(account,cutoff) VALUES (?,?)
        ON CONFLICT(account) DO UPDATE SET cutoff=max(cutoff,excluded.cutoff)""",(account,value))

def clear(con,account,personality):
    resolve(personality)
    return con.execute("""INSERT OR IGNORE INTO shared_context_exclusions(request_id)
        SELECT c.request_id FROM communications c
        JOIN conversation_messages m ON m.request_id=c.request_id
        JOIN conversation_metadata v ON v.conversation_id=m.conversation_id
        WHERE v.owner_account_id=? AND c.personality=?""",(account,personality)).rowcount

def inherit_exclusion(con,old,new):
    con.execute("""INSERT OR IGNORE INTO shared_context_exclusions(request_id)
        SELECT ? FROM shared_context_exclusions WHERE request_id=?""",(new,old))

def cancel_processing(con,account):
    return con.execute("""UPDATE messaging_jobs SET status='cancelled',response=NULL,
        updated_at=CURRENT_TIMESTAMP WHERE account_id=? AND status='processing'""",(account,)).rowcount

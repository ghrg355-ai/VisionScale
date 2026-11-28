"""Quarantined attachment intake. No file parsing, serving or model access."""
import os,re,uuid,hashlib
from contextlib import closing
from flask import request,g,jsonify
LIMIT=5*1024*1024
QUOTA=50*1024*1024
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS attachments (id TEXT PRIMARY KEY, owner_account_id INTEGER NOT NULL REFERENCES auth_accounts(id), conversation_id TEXT NOT NULL REFERENCES conversations(id), filename TEXT NOT NULL, size INTEGER NOT NULL, sha256 TEXT NOT NULL, status TEXT NOT NULL CHECK(status='quarantined'), created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS attachment_audit (id INTEGER PRIMARY KEY, owner_account_id INTEGER NOT NULL REFERENCES auth_accounts(id), attachment_id TEXT, event TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
def valid(name,data):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,119}",name) or ".." in name: return False
    ext=os.path.splitext(name)[1].lower()
    if ext==".pdf": return data.startswith(b"%PDF-")
    if ext==".png": return data.startswith(bytes.fromhex("89504e470d0a1a0a"))
    if ext in (".jpg",".jpeg"): return data.startswith(bytes.fromhex("ffd8ff"))
    if ext==".txt":
        try: return "\x00" not in data.decode("utf-8")
        except UnicodeError: return False
    return False
def install(app,db,admin):
    @app.post("/api/attachments")
    @admin
    def upload_attachment():
        uid=g.identity[0]
        cid=request.form.get("conversation_id","")
        f=request.files.get("file")
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            def deny(reason,status):
                con.execute("INSERT INTO attachment_audit(owner_account_id,event) VALUES (?,?)",(uid,reason))
                return jsonify(error=reason),status
            if not con.execute("SELECT 1 FROM conversation_metadata m JOIN conversations c ON c.id=m.conversation_id WHERE m.conversation_id=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND c.archived=0",(cid,uid)).fetchone(): return deny("Conversation unavailable",404)
            if not f or len(request.files)!=1: return deny("One file required",400)
            data=f.stream.read(LIMIT+1)
            if len(data)>LIMIT: return deny("File too large",413)
            if not data or not valid(f.filename or "",data): return deny("Invalid file",400)
            if con.execute("SELECT COALESCE(SUM(size),0) FROM attachments WHERE owner_account_id=?",(uid,)).fetchone()[0]+len(data)>QUOTA: return deny("Quota exceeded",409)
            # Database-backed blobs are isolated from the web root and committed atomically.
            aid=uuid.uuid4().hex
            con.execute("CREATE TABLE IF NOT EXISTS attachment_blobs (id TEXT PRIMARY KEY REFERENCES attachments(id), content BLOB NOT NULL)")
            con.execute("INSERT INTO attachments(id,owner_account_id,conversation_id,filename,size,sha256,status) VALUES (?,?,?,?,?,?,'quarantined')",(aid,uid,cid,f.filename,len(data),hashlib.sha256(data).hexdigest()))
            con.execute("INSERT INTO attachment_blobs VALUES (?,?)",(aid,data))
            con.execute("INSERT INTO attachment_audit(owner_account_id,attachment_id,event) VALUES (?,?,'quarantined')",(uid,aid))
            return jsonify(id=aid,status="quarantined",size=len(data)),201
    @app.get("/api/attachments")
    @admin
    def list_attachments():
        with closing(db()) as con:
            rows=con.execute("SELECT a.id,a.filename,a.size,a.status FROM attachments a JOIN conversation_metadata m ON m.conversation_id=a.conversation_id WHERE a.owner_account_id=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND a.conversation_id=? ORDER BY a.created_at DESC LIMIT 100",(g.identity[0],g.identity[0],request.args.get("conversation_id","")))
            return jsonify(attachments=[dict(zip(("id","filename","size","status"),r)) for r in rows])

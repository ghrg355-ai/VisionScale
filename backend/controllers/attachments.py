"""Quarantined attachment intake. No file parsing, serving or model access."""
import os,re,uuid,hashlib
from backend.services.malware_scan import eligible
from contextlib import closing
from flask import request,g,jsonify
LIMIT=5*1024*1024
QUOTA=50*1024*1024
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS attachments (id TEXT PRIMARY KEY, owner_account_id INTEGER NOT NULL REFERENCES auth_accounts(id), conversation_id TEXT NOT NULL REFERENCES conversations(id), filename TEXT NOT NULL, size INTEGER NOT NULL, sha256 TEXT NOT NULL, status TEXT NOT NULL CHECK(status='quarantined'), created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS attachment_audit (id INTEGER PRIMARY KEY, owner_account_id INTEGER NOT NULL REFERENCES auth_accounts(id), attachment_id TEXT, event TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS attachment_blobs (id TEXT PRIMARY KEY REFERENCES attachments(id), content BLOB NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS attachment_retention (id TEXT PRIMARY KEY REFERENCES attachments(id), expires_at TEXT NOT NULL)")
    con.execute("INSERT OR IGNORE INTO attachment_retention SELECT id,datetime(created_at,'+30 days') FROM attachments")
    con.execute("CREATE TABLE IF NOT EXISTS attachment_analysis_grants (id TEXT PRIMARY KEY, attachment_id TEXT NOT NULL REFERENCES attachments(id) ON DELETE CASCADE, owner_account_id INTEGER NOT NULL REFERENCES auth_accounts(id), digest TEXT NOT NULL, expires_at TEXT NOT NULL, consumed INTEGER NOT NULL DEFAULT 0)")
    from backend.services.malware_scan import schema as scan_schema
    scan_schema(con)
def purge(con,uid):
    ids=con.execute("SELECT a.id FROM attachments a JOIN attachment_retention r ON r.id=a.id JOIN conversation_metadata m ON m.conversation_id=a.conversation_id WHERE a.owner_account_id=? AND m.owner_account_id=? AND r.expires_at<=CURRENT_TIMESTAMP LIMIT 100",(uid,uid)).fetchall()
    for (aid,) in ids: remove(con,uid,aid,"expired")
    return len(ids)
def remove(con,uid,aid,event):
    con.execute("DELETE FROM attachment_analysis_grants WHERE attachment_id=?",(aid,))
    con.execute("DELETE FROM attachment_blobs WHERE id=?",(aid,))
    con.execute("DELETE FROM attachment_retention WHERE id=?",(aid,))
    con.execute("DELETE FROM attachments WHERE id=? AND owner_account_id=?",(aid,uid))
    con.execute("INSERT INTO attachment_audit(owner_account_id,attachment_id,event) VALUES (?,?,?)",(uid,aid,event))
def owned(con,uid,aid):
    return con.execute("SELECT a.filename,a.size,a.sha256,b.content FROM attachments a JOIN conversation_metadata m ON m.conversation_id=a.conversation_id LEFT JOIN attachment_blobs b ON b.id=a.id WHERE a.id=? AND a.owner_account_id=? AND m.owner_account_id=?",(aid,uid,uid)).fetchone()
def intact(row):
    return row[3] is not None and len(row[3])==row[1] and hashlib.sha256(row[3]).hexdigest()==row[2]
def valid(name,data):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,119}",name) or ".." in name: return False
    ext=os.path.splitext(name)[1].lower()
    if ext==".pdf": return data.startswith(b"%PDF-")
    if ext==".png": return data.startswith(bytes.fromhex("89504e470d0a1a0a"))
    if ext in (".jpg",".jpeg"): return data.startswith(bytes.fromhex("ffd8ff"))
    if ext in (".docx",".xlsx",".pptx"): return data.startswith(b"PK\x03\x04")
    if ext in (".txt",".csv"):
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
            if not f or len(list(request.files.items(multi=True)))!=1: return deny("One file required",400)
            data=f.stream.read(LIMIT+1)
            if len(data)>LIMIT: return deny("File too large",413)
            if not data or not valid(f.filename or "",data): return deny("Invalid file",400)
            if con.execute("SELECT COALESCE(SUM(size),0) FROM attachments WHERE owner_account_id=?",(uid,)).fetchone()[0]+len(data)>QUOTA: return deny("Quota exceeded",409)
            # Database-backed blobs are isolated from the web root and committed atomically.
            aid=uuid.uuid4().hex
            con.execute("CREATE TABLE IF NOT EXISTS attachment_blobs (id TEXT PRIMARY KEY REFERENCES attachments(id), content BLOB NOT NULL)")
            con.execute("INSERT INTO attachments(id,owner_account_id,conversation_id,filename,size,sha256,status) VALUES (?,?,?,?,?,?,'quarantined')",(aid,uid,cid,f.filename,len(data),hashlib.sha256(data).hexdigest()))
            con.execute("INSERT INTO attachment_blobs VALUES (?,?)",(aid,data))
            con.execute("INSERT INTO attachment_retention VALUES (?,datetime(\u0027now\u0027,\u0027+30 days\u0027))",(aid,))
            con.execute("INSERT INTO attachment_audit(owner_account_id,attachment_id,event) VALUES (?,?,'quarantined')",(uid,aid))
            return jsonify(id=aid,status="quarantined",size=len(data)),201
    @app.get("/api/attachments")
    @admin
    def list_attachments():
        with closing(db()) as con:
            rows=con.execute("SELECT a.id,a.filename,a.size,a.status FROM attachments a JOIN conversation_metadata m ON m.conversation_id=a.conversation_id WHERE a.owner_account_id=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND a.conversation_id=? ORDER BY a.created_at DESC LIMIT 100",(g.identity[0],g.identity[0],request.args.get("conversation_id","")))
            items=[]
            for r in rows:
                item=dict(zip(("id","filename","size","status"),r))
                record=con.execute("SELECT s.verdict,s.scanned_at,s.scanned_at>datetime('now','-24 hours') FROM attachment_scans s JOIN attachments a ON a.id=s.attachment_id WHERE a.id=? AND s.owner=a.owner_account_id AND s.digest=a.sha256",(r[0],)).fetchone()
                row=owned(con,g.identity[0],r[0])
                item["scan_status"]="unscanned"
                if con.execute("SELECT 1 FROM attachment_scan_leases WHERE attachment_id=? AND expires_at>CURRENT_TIMESTAMP",(r[0],)).fetchone(): item["scan_status"]="scanning"
                elif record and row and intact(row):
                    item["scan_status"]=record[0] if record[2] else "expired"
                    item["scanned_at"]=record[1]
                items.append(item)
            return jsonify(attachments=items)

    @app.get("/api/attachments/scanner-health")
    @admin
    def scanner_health():
        from backend.services.malware_scan import health
        return jsonify(health())

    @app.get("/api/attachments/quota")
    @admin
    def quota():
        with closing(db()) as con:
            used=con.execute("SELECT COALESCE(SUM(size),0) FROM attachments WHERE owner_account_id=?",(g.identity[0],)).fetchone()[0]
            return jsonify(used=used,limit=QUOTA)
    @app.post("/api/attachments/purge-expired")
    @admin
    def purge_expired():
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            return jsonify(deleted=purge(con,g.identity[0]))
    @app.delete("/api/attachments/<aid>")
    @admin
    def delete_attachment(aid):
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not owned(con,g.identity[0],aid): return jsonify(error="Unavailable"),404
            remove(con,g.identity[0],aid,"deleted")
            return jsonify(deleted=True)
    @app.post("/api/attachments/<aid>/verify")
    @admin
    def verify_attachment(aid):
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            row=owned(con,g.identity[0],aid)
            if not row: return jsonify(error="Unavailable"),404
            ok=intact(row)
            con.execute("INSERT INTO attachment_audit(owner_account_id,attachment_id,event) VALUES (?,?,?)",(g.identity[0],aid,"integrity_ok" if ok else "integrity_failed"))
            return jsonify(integrity_ok=ok),200 if ok else 409
    @app.patch("/api/attachments/<aid>")
    @admin
    def metadata(aid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"retention_days"} or type(d["retention_days"]) is not int or not 1<=d["retention_days"]<=365: return jsonify(error="Invalid retention"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not owned(con,g.identity[0],aid): return jsonify(error="Unavailable"),404
            con.execute("UPDATE attachment_retention SET expires_at=datetime('now',?) WHERE id=?",("+"+str(d["retention_days"])+" days",aid))
            con.execute("INSERT INTO attachment_audit(owner_account_id,attachment_id,event) VALUES (?,?,'retention_changed')",(g.identity[0],aid))
            return jsonify(saved=True)

    @app.post("/api/attachments/<aid>/inspect")
    @admin
    def inspect_attachment(aid):
        from backend.services.document_inspection import inspect
        uid=g.identity[0]
        with closing(db()) as con:
            row=owned(con,uid,aid)
            if not row or not con.execute("SELECT 1 FROM attachments a JOIN conversation_metadata m ON m.conversation_id=a.conversation_id JOIN attachment_retention r ON r.id=a.id WHERE a.id=? AND m.deleted_at IS NULL AND r.expires_at>CURRENT_TIMESTAMP",(aid,)).fetchone(): return jsonify(error="Unavailable"),404
            if not intact(row): return jsonify(error="Integrity failure"),409
            if not eligible(con,uid,aid,row[3]): return jsonify(error="Clean scan required"),409
        try:
            result=inspect(row[0],row[3])
        except ValueError:
            with closing(db()) as con,con:
                con.execute("INSERT INTO attachment_audit(owner_account_id,attachment_id,event) VALUES (?,?,'inspection_failed')",(uid,aid))
            return jsonify(error="Inspection rejected"),422
        with closing(db()) as con,con:
            con.execute("BEGIN IMMEDIATE")
            if not owned(con,uid,aid) or not con.execute("SELECT 1 FROM attachments a JOIN conversation_metadata m ON m.conversation_id=a.conversation_id JOIN attachment_retention r ON r.id=a.id WHERE a.id=? AND m.deleted_at IS NULL AND r.expires_at>CURRENT_TIMESTAMP",(aid,)).fetchone(): return jsonify(error="Unavailable"),404
            if owned(con,uid,aid)!=row or not eligible(con,uid,aid,row[3]): return jsonify(error="Clean scan required"),409
            excerpt_digest = hashlib.sha256(result["text"].encode()).hexdigest()
            previous_review = con.execute(
                "SELECT digest, excerpt_digest FROM attachment_reviews WHERE attachment_id=?",
                (aid,),
            ).fetchone()
            if previous_review != (row[2], excerpt_digest):
                con.execute("DELETE FROM attachment_analysis_grants WHERE attachment_id=?", (aid,))
            con.execute(
                "INSERT OR REPLACE INTO attachment_reviews(attachment_id,digest,excerpt_digest) VALUES (?,?,?)",
                (aid,row[2],excerpt_digest),
            )
            con.execute("INSERT INTO attachment_audit(owner_account_id,attachment_id,event) VALUES (?,?,'inspected')",(uid,aid))
        return jsonify(
            status="quarantined", inspection=result,
            visual_available=bool(os.environ.get("VISION_VISUAL_MODEL"))
            and result["metadata"].get("format") in ("PNG", "JPEG"),
        )

    @app.post("/api/attachments/<aid>/scan")
    @admin
    def scan_attachment(aid):
        from backend.services.malware_scan import scan
        uid=g.identity[0]
        payload=request.get_json(silent=True)
        if not isinstance(payload,dict) or set(payload)!={"confirmed"} or payload["confirmed"] is not True: return jsonify(error="Confirmation required"),400
        def active(con):
            return con.execute("SELECT 1 FROM attachments a JOIN conversation_metadata m ON m.conversation_id=a.conversation_id JOIN attachment_retention r ON r.id=a.id JOIN conversations c ON c.id=a.conversation_id WHERE a.id=? AND a.owner_account_id=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND c.archived=0 AND r.expires_at>CURRENT_TIMESTAMP",(aid,uid,uid)).fetchone()
        with closing(db()) as con,con:
            con.execute("BEGIN IMMEDIATE")
            row=owned(con,uid,aid)
            if not row or not active(con):
                con.execute("INSERT INTO attachment_audit(owner_account_id,event) VALUES (?,'scan_denied')",(uid,))
                return jsonify(error="Unavailable"),404
            con.execute("DELETE FROM attachment_scan_leases WHERE attachment_id=? AND expires_at<=CURRENT_TIMESTAMP",(aid,))
            token=uuid.uuid4().hex
            if con.execute("INSERT OR IGNORE INTO attachment_scan_leases VALUES (?,?,datetime('now','+3 minutes'))",(aid,token)).rowcount!=1: return jsonify(error="Scan in progress"),409
            con.execute("DELETE FROM attachment_reviews WHERE attachment_id=?",(aid,))
            con.execute("DELETE FROM attachment_scans WHERE attachment_id=?",(aid,))
            con.execute("DELETE FROM attachment_analysis_grants WHERE attachment_id=?",(aid,))
        verdict=scan(row[3]) if intact(row) and valid(row[0],row[3]) else "error"
        with closing(db()) as con,con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute("DELETE FROM attachment_scan_leases WHERE attachment_id=? AND token=? AND expires_at>CURRENT_TIMESTAMP",(aid,token)).rowcount!=1: return jsonify(error="Scan expired"),409
            if owned(con,uid,aid)!=row or not active(con): return jsonify(error="Unavailable"),404
            con.execute("INSERT OR REPLACE INTO attachment_scans(attachment_id,owner,digest,verdict) VALUES (?,?,?,?)",(aid,uid,row[2],verdict))
            con.execute("INSERT INTO attachment_audit(owner_account_id,attachment_id,event) VALUES (?,?,?)",(uid,aid,"scan_"+verdict))
        return jsonify(verdict=verdict,sha256=row[2]),200 if verdict!="error" else 503

    from backend.controllers.document_analysis import install_analysis
    install_analysis(app,db,admin,owned,intact)

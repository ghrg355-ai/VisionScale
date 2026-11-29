"""Private, explicitly approved exports of existing AI conversation responses."""
import hashlib,uuid,io,re
from contextlib import closing
from flask import request,g,jsonify,send_file
from backend.services.generated_render import render,FORMATS
from backend.services.structured_documents import render_structured
from backend.services.structured_model import generate_structured
LIMIT=5*1024*1024
QUOTA=50*1024*1024
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS generated_documents(id TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES auth_accounts(id), conversation_id TEXT NOT NULL REFERENCES conversations(id), filename TEXT NOT NULL, format TEXT NOT NULL, source_id TEXT NOT NULL, source_digest TEXT NOT NULL, size INTEGER NOT NULL, digest TEXT NOT NULL, content BLOB NOT NULL, expires_at TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS generated_document_audit(id INTEGER PRIMARY KEY, owner INTEGER NOT NULL, document_id TEXT, event TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
def audit(con,uid,did,event):
    did=did if isinstance(did,str) and re.fullmatch(r"[0-9a-f]{32}",did) else None
    con.execute("INSERT INTO generated_document_audit(owner,document_id,event) VALUES (?,?,?)",(uid,did,event))
def digest(data): return hashlib.sha256(data).hexdigest()
def source(con,uid,cid,rid):
    return con.execute("SELECT x.response FROM communications x JOIN conversation_messages cm ON cm.request_id=x.request_id JOIN conversation_metadata m ON m.conversation_id=cm.conversation_id JOIN conversations c ON c.id=m.conversation_id WHERE cm.conversation_id=? AND x.request_id=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND c.archived=0 AND x.status='ok'",(cid,rid,uid)).fetchone()
def ai_allowed(con,uid):
    return con.execute("SELECT 1 FROM main_admin_identity m JOIN auth_accounts a ON a.id=m.account_id WHERE a.id=? AND a.disabled=0 AND a.role='admin' AND EXISTS (SELECT 1 FROM ai_control WHERE id=1 AND paused=0) AND EXISTS (SELECT 1 FROM departments WHERE name='Communication' AND enabled=1)",(uid,)).fetchone()
def cleanup_generated(db):
    with closing(db()) as con,con:
        con.execute("BEGIN IMMEDIATE")
        rows=con.execute("SELECT id,owner FROM generated_documents WHERE expires_at<=CURRENT_TIMESTAMP LIMIT 100").fetchall()
        for did,uid in rows:
            con.execute("DELETE FROM generated_documents WHERE id=?",(did,))
            audit(con,uid,did,"expired")
        return len(rows)
def install(app,db,admin):
    from backend.controllers.document_versions import install as install_versions
    install_versions(app,db,admin,QUOTA,audit)
    @app.get("/api/generated-documents")
    @admin
    def list_generated_documents():
        uid=g.identity[0]
        with closing(db()) as con:
            rows=con.execute("SELECT d.id,d.filename,d.format,d.size,d.digest,d.source_id,d.expires_at FROM generated_documents d JOIN conversation_metadata m ON m.conversation_id=d.conversation_id WHERE d.owner=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND d.expires_at>CURRENT_TIMESTAMP ORDER BY d.expires_at DESC LIMIT 200",(uid,uid)).fetchall()
            return jsonify(documents=[dict(zip(("id","filename","format","size","sha256","source_request_id","expires_at"),row)) for row in rows])
    @app.get("/api/generated-documents/quota")
    @admin
    def generated_document_quota():
        with closing(db()) as con:
            used=con.execute("SELECT COALESCE(SUM(size),0) FROM generated_documents WHERE owner=?",(g.identity[0],)).fetchone()[0]
            return jsonify(used=used,limit=QUOTA)

    @app.post("/api/generated-documents")
    @admin
    def create_generated_document():
        d=request.get_json(silent=True);uid=g.identity[0]
        if not isinstance(d,dict) or set(d) not in ({"conversation_id","request_id","format","title","confirmed"},{"conversation_id","request_id","format","title","confirmed","structured"}) or d["confirmed"] is not True or not all(isinstance(d[k],str) for k in ("conversation_id","request_id","format","title")) or d["format"] not in FORMATS or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,79}",d["title"]): return jsonify(error="Invalid generation authorization"),400
        cid,rid,fmt,title=(d[k] for k in ("conversation_id","request_id","format","title"))
        with closing(db()) as con:
            row=source(con,uid,cid,rid)
        if not row:
            with closing(db()) as con,con: audit(con,uid,None,"source_denied")
            return jsonify(error="Source unavailable"),404
        body=row[0];sd=digest(body.encode())
        try:
            if d.get("structured") is True:
                with closing(db()) as con,con:
                    if not ai_allowed(con,uid): return jsonify(error="AI unavailable"),409
                    audit(con,uid,None,"structured_generation_authorized")
                content=generate_structured(body)
            else: content=body
            data=(render_structured if d.get("structured") is True else render)(fmt,title,content,"Conversation "+cid+" / response "+rid+" / SHA-256 "+sd)
        except Exception:
            with closing(db()) as con,con: audit(con,uid,None,"generation_failed")
            return jsonify(error="Generation failed"),422
        if not data or len(data)>LIMIT: return jsonify(error="Output too large"),413
        did=uuid.uuid4().hex;name=title+"."+fmt;sha=digest(data)
        with closing(db()) as con,con:
            con.execute("BEGIN IMMEDIATE")
            if d.get("structured") is True and not ai_allowed(con,uid):
                audit(con,uid,None,"generation_revoked");return jsonify(error="AI unavailable"),409
            if source(con,uid,cid,rid)!=row: return jsonify(error="Source changed"),409
            if con.execute("SELECT COALESCE(SUM(size),0) FROM generated_documents WHERE owner=?",(uid,)).fetchone()[0]+len(data)>QUOTA:
                audit(con,uid,None,"quota_denied");return jsonify(error="Quota exceeded"),409
            con.execute("INSERT INTO generated_documents VALUES (?,?,?,?,?,?,?,?,?,?,datetime('now','+30 days'))",(did,uid,cid,name,fmt,rid,sd,len(data),sha,data))
            audit(con,uid,did,"generated")
        return jsonify(id=did,filename=name,sha256=sha,source_request_id=rid),201
    @app.get("/api/generated-documents/<did>/download")
    @admin
    def download_generated_document(did):
        uid=g.identity[0]
        with closing(db()) as con,con:
            row=con.execute("SELECT d.filename,d.format,d.size,d.digest,d.content FROM generated_documents d JOIN conversation_metadata m ON m.conversation_id=d.conversation_id WHERE d.id=? AND d.owner=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND d.expires_at>CURRENT_TIMESTAMP",(did,uid,uid)).fetchone()
            if not row:
                audit(con,uid,did,"download_denied");return jsonify(error="Unavailable"),404
            name,fmt,size,sha,data=row
            if len(data)!=size or digest(data)!=sha:
                audit(con,uid,did,"integrity_failed");return jsonify(error="Integrity failure"),409
            audit(con,uid,did,"downloaded")
        response=send_file(io.BytesIO(data),mimetype=FORMATS[fmt],as_attachment=True,download_name=name,max_age=0)
        response.headers["Cache-Control"]="no-store";response.headers["X-Content-Type-Options"]="nosniff"
        return response
    @app.delete("/api/generated-documents/<did>")
    @admin
    def delete_generated_document(did):
        uid=g.identity[0]
        with closing(db()) as con,con:
            if con.execute("DELETE FROM generated_documents WHERE id=? AND owner=? AND EXISTS (SELECT 1 FROM conversation_metadata m WHERE m.conversation_id=generated_documents.conversation_id AND m.owner_account_id=generated_documents.owner AND m.deleted_at IS NULL)",(did,uid)).rowcount!=1:
                audit(con,uid,did,"delete_denied");return jsonify(error="Unavailable"),404
            audit(con,uid,did,"deleted")
        return jsonify(deleted=True)
    @app.post("/api/generated-documents/purge-expired")
    @admin
    def purge_generated_documents():
        uid=g.identity[0]
        with closing(db()) as con,con:
            con.execute("BEGIN IMMEDIATE")
            ids=con.execute("SELECT id FROM generated_documents WHERE owner=? AND expires_at<=CURRENT_TIMESTAMP LIMIT 100",(uid,)).fetchall()
            for (did,) in ids:
                con.execute("DELETE FROM generated_documents WHERE id=?",(did,));audit(con,uid,did,"expired")
        return jsonify(deleted=len(ids))

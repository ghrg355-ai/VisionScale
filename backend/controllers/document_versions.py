"""Immutable document version links; restore creates a new snapshot."""
import uuid,hashlib
from contextlib import closing
from flask import g,request,jsonify
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS document_versions(document_id TEXT PRIMARY KEY REFERENCES generated_documents(id) ON DELETE CASCADE, family_id TEXT NOT NULL, version INTEGER NOT NULL CHECK(version>0), parent_id TEXT, UNIQUE(family_id,version))")
    con.execute("INSERT OR IGNORE INTO document_versions(document_id,family_id,version) SELECT id,id,1 FROM generated_documents WHERE id NOT IN (SELECT document_id FROM document_versions)")
    con.execute("CREATE TABLE IF NOT EXISTS document_version_ledger(document_id TEXT PRIMARY KEY, family_id TEXT NOT NULL, version INTEGER NOT NULL, parent_id TEXT, UNIQUE(family_id,version))")
    con.execute("INSERT OR IGNORE INTO document_version_ledger SELECT document_id,family_id,version,parent_id FROM document_versions")
    con.execute("CREATE TRIGGER IF NOT EXISTS version_ledger_insert AFTER INSERT ON document_versions BEGIN INSERT INTO document_version_ledger VALUES (NEW.document_id,NEW.family_id,NEW.version,NEW.parent_id); END")
def install(app,db,admin,quota,audit):
    def owned(con,uid,did):
        return con.execute("SELECT d.*,v.family_id,v.version FROM generated_documents d JOIN document_versions v ON v.document_id=d.id JOIN conversation_metadata m ON m.conversation_id=d.conversation_id WHERE d.id=? AND d.owner=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND d.expires_at>CURRENT_TIMESTAMP",(did,uid,uid)).fetchone()
    @app.get("/api/generated-documents/<did>/versions")
    @admin
    def document_versions(did):
        uid=g.identity[0]
        with closing(db()) as con,con:
            schema(con)
            row=owned(con,uid,did)
            if not row: return jsonify(error="Unavailable"),404
            rows=con.execute("SELECT d.id,v.version,v.parent_id,d.filename,d.digest,d.size,d.expires_at FROM generated_documents d JOIN document_versions v ON v.document_id=d.id JOIN conversation_metadata m ON m.conversation_id=d.conversation_id WHERE v.family_id=? AND d.owner=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND d.expires_at>CURRENT_TIMESTAMP ORDER BY v.version DESC LIMIT 200",(row[-2],uid,uid)).fetchall()
            return jsonify(versions=[dict(zip(("id","version","parent_id","filename","sha256","size","expires_at"),x)) for x in rows])
    @app.post("/api/generated-documents/<did>/restore-version")
    @admin
    def restore_document_version(did):
        uid=g.identity[0]
        if request.get_json(silent=True)!={"confirmed":True}: return jsonify(error="Confirmation required"),400
        with closing(db()) as con,con:
            con.execute("BEGIN IMMEDIATE")
            schema(con)
            row=owned(con,uid,did)
            if not row:
                audit(con,uid,did,"version_restore_denied");return jsonify(error="Unavailable"),404
            _,owner,cid,filename,fmt,source_id,source_digest,size,digest,content,expiry,family,version=row
            if len(content)!=size or hashlib.sha256(content).hexdigest()!=digest:
                audit(con,uid,did,"version_integrity_failed");return jsonify(error="Integrity failure"),409
            used=con.execute("SELECT COALESCE(SUM(size),0) FROM generated_documents WHERE owner=?",(uid,)).fetchone()[0]
            if used+size>quota: return jsonify(error="Quota exceeded"),409
            next_version=con.execute("SELECT COALESCE(MAX(version),0)+1 FROM document_version_ledger WHERE family_id=?",(family,)).fetchone()[0]
            new=uuid.uuid4().hex
            con.execute("INSERT INTO generated_documents VALUES (?,?,?,?,?,?,?,?,?,?,?)",(new,owner,cid,filename,fmt,source_id,source_digest,size,digest,content,expiry))
            con.execute("INSERT INTO document_versions VALUES (?,?,?,?)",(new,family,next_version,did))
            audit(con,uid,new,"version_restored")
            return jsonify(id=new,version=next_version,parent_id=did,sha256=digest),201

    @app.post("/api/generated-documents/<did>/compare-version")
    @admin
    def compare_document_version(did):
        uid=g.identity[0];data=request.get_json(silent=True)
        if not isinstance(data,dict) or set(data)!={"other_id"} or not isinstance(data["other_id"],str): return jsonify(error="Invalid comparison"),400
        with closing(db()) as con,con:
            schema(con)
            left=owned(con,uid,did);right=owned(con,uid,data["other_id"])
            if not left or not right or left[-2]!=right[-2]:
                audit(con,uid,did,"version_compare_denied");return jsonify(error="Unavailable"),404
            for row in (left,right):
                if len(row[9])!=row[7] or hashlib.sha256(row[9]).hexdigest()!=row[8]:
                    audit(con,uid,did,"version_integrity_failed");return jsonify(error="Integrity failure"),409
            audit(con,uid,did,"versions_compared")
            return jsonify(identical=left[8]==right[8],left_version=left[-1],right_version=right[-1],left_size=left[7],right_size=right[7])

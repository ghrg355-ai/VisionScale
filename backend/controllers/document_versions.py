"""Immutable document version links; restore creates a new snapshot."""
import uuid,hashlib,json,difflib
from contextlib import closing
from flask import g,request,jsonify
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS document_versions(document_id TEXT PRIMARY KEY REFERENCES generated_documents(id) ON DELETE CASCADE, family_id TEXT NOT NULL, version INTEGER NOT NULL CHECK(version>0), parent_id TEXT, UNIQUE(family_id,version))")
    con.execute("INSERT OR IGNORE INTO document_versions(document_id,family_id,version) SELECT id,id,1 FROM generated_documents WHERE id NOT IN (SELECT document_id FROM document_versions)")
    con.execute("CREATE TABLE IF NOT EXISTS document_version_ledger(document_id TEXT PRIMARY KEY, family_id TEXT NOT NULL, version INTEGER NOT NULL, parent_id TEXT, UNIQUE(family_id,version))")
    con.execute("INSERT OR IGNORE INTO document_version_ledger SELECT document_id,family_id,version,parent_id FROM document_versions")
    con.execute("CREATE TRIGGER IF NOT EXISTS version_ledger_insert AFTER INSERT ON document_versions BEGIN INSERT INTO document_version_ledger VALUES (NEW.document_id,NEW.family_id,NEW.version,NEW.parent_id); END")
    for event in ("UPDATE","DELETE"):
        con.execute("CREATE TRIGGER IF NOT EXISTS ledger_no_"+event.lower()+" BEFORE "+event+" ON document_version_ledger BEGIN SELECT RAISE(ABORT,'Immutable version ledger'); END")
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
            if not row:
                audit(con,uid,None,"version_history_denied");return jsonify(error="Unavailable"),404
            rows=con.execute("SELECT d.id,v.version,v.parent_id,d.filename,d.digest,d.size,d.expires_at FROM generated_documents d JOIN document_versions v ON v.document_id=d.id JOIN conversation_metadata m ON m.conversation_id=d.conversation_id WHERE v.family_id=? AND d.owner=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND d.expires_at>CURRENT_TIMESTAMP ORDER BY v.version DESC LIMIT 200",(row[-2],uid,uid)).fetchall()
            history=con.execute("SELECT version,parent_id,document_id FROM document_version_ledger WHERE family_id=? ORDER BY version DESC LIMIT 200",(row[-2],)).fetchall()
            return jsonify(versions=[dict(zip(("id","version","parent_id","filename","sha256","size","expires_at"),x)) for x in rows],history=[dict(version=n,parent_id=p,id=i,available=any(x[0]==i for x in rows)) for n,p,i in history])
    @app.post("/api/generated-documents/<did>/restore-version")
    @admin
    def restore_document_version(did):
        uid=g.identity[0]
        if not isinstance(request.get_json(silent=True),dict) or set(request.get_json())!={"confirmed"} or request.get_json()["confirmed"] is not True: return jsonify(error="Confirmation required"),400
        with closing(db()) as con,con:
            con.execute("BEGIN IMMEDIATE")
            schema(con)
            row=owned(con,uid,did)
            if not row:
                audit(con,uid,None,"version_restore_denied");return jsonify(error="Unavailable"),404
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
                audit(con,uid,None,"version_compare_denied");return jsonify(error="Unavailable"),404
            for row in (left,right):
                if len(row[9])!=row[7] or hashlib.sha256(row[9]).hexdigest()!=row[8]:
                    audit(con,uid,did,"version_integrity_failed");return jsonify(error="Integrity failure"),409
            audit(con,uid,did,"versions_compared")
            diff=None
            if left[4]==right[4]=="txt" and max(left[7],right[7])<=16000:
                diff="".join(difflib.unified_diff(left[9].decode("utf-8").splitlines(True),right[9].decode("utf-8").splitlines(True),fromfile="previous",tofile="revised"))[:32000]
            return jsonify(identical=left[8]==right[8],left_version=left[-1],right_version=right[-1],left_size=left[7],right_size=right[7],diff=diff)

    @app.post("/api/generated-documents/<did>/revise")
    @admin
    def revise_document(did):
        from backend.controllers.generated_documents import ai_allowed,LIMIT
        from backend.services.generated_render import render
        from backend.services.structured_documents import render_structured
        from backend.services.structured_model import generate_structured
        uid=g.identity[0];data=request.get_json(silent=True)
        if not isinstance(data,dict) or set(data)!={"confirmed","mode","text"} or data["confirmed"] is not True or data["mode"] not in ("manual","ai") or not isinstance(data["text"],str) or not 0<len(data["text"])<=8000:
            return jsonify(error="Invalid revision"),400
        mode=data["mode"]
        with closing(db()) as con,con:
            schema(con)
            row=owned(con,uid,did)
            if not row:
                audit(con,uid,None,"revision_denied");return jsonify(error="Unavailable"),404
            if len(row[9])!=row[7] or hashlib.sha256(row[9]).hexdigest()!=row[8]:
                audit(con,uid,did,"version_integrity_failed");return jsonify(error="Integrity failure"),409
            if mode=="ai" and (row[4]!="txt" or row[7]>7000 or not ai_allowed(con,uid)):
                return jsonify(error="AI revision unavailable"),409
            audit(con,uid,did,"revision_authorized")
        try:
            title=row[3].rsplit(".",1)[0]
            provenance="Parent snapshot "+did+" SHA-256 "+row[8]
            if mode=="ai":
                raw=generate_structured(json.dumps({"previous":row[9].decode("utf-8"),"requested_revision":data["text"]},ensure_ascii=False))
                content=render_structured(row[4],title,raw,provenance)
            else:
                content=render(row[4],title,data["text"],provenance)
        except Exception:
            with closing(db()) as con,con: audit(con,uid,did,"revision_failed")
            return jsonify(error="Revision failed"),422
        with closing(db()) as con,con:
            con.execute("BEGIN IMMEDIATE")
            if owned(con,uid,did)!=row or (mode=="ai" and not ai_allowed(con,uid)):
                audit(con,uid,did,"revision_revoked");return jsonify(error="Unavailable"),409
            used=con.execute("SELECT COALESCE(SUM(size),0) FROM generated_documents WHERE owner=?",(uid,)).fetchone()[0]
            if len(content)>LIMIT or used+len(content)>quota: return jsonify(error="Quota exceeded"),409
            version=con.execute("SELECT COALESCE(MAX(version),0)+1 FROM document_version_ledger WHERE family_id=?",(row[-2],)).fetchone()[0]
            new=uuid.uuid4().hex;digest=hashlib.sha256(content).hexdigest()
            con.execute("INSERT INTO generated_documents VALUES (?,?,?,?,?,?,?,?,?,?,?)",(new,*row[1:7],len(content),digest,content,row[10]))
            con.execute("INSERT INTO document_versions VALUES (?,?,?,?)",(new,row[-2],version,did))
            audit(con,uid,new,"revision_"+mode)
            return jsonify(id=new,version=version,parent_id=did,sha256=digest),201

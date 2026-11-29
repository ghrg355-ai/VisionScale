import json, sqlite3
from contextlib import closing
from flask import jsonify, request, g

def install(app,db,admin):
    @app.get("/api/conversation-library")
    @admin
    def library():
        term=request.args.get("q","")[:120]
        state=request.args.get("state","active")
        if state not in ("active","archived","trash"): return jsonify(error="Invalid state"),400
        with closing(db()) as con:
            con.row_factory=sqlite3.Row
            rows=con.execute("""SELECT c.id,c.title,c.archived,m.deleted_at,COALESCE(o.folder,'') AS folder,COALESCE(o.tags,'[]') AS tags FROM conversations c JOIN conversation_metadata m ON m.conversation_id=c.id LEFT JOIN conversation_organization o ON o.conversation_id=c.id WHERE (m.owner_account_id IS NULL OR m.owner_account_id=?) AND ((?='trash' AND m.deleted_at IS NOT NULL) OR (?!='trash' AND m.deleted_at IS NULL AND c.archived=?)) AND (instr(lower(c.title),lower(?))>0 OR instr(lower(COALESCE(o.folder,'')),lower(?))>0 OR instr(lower(COALESCE(o.tags,'')),lower(?))>0 OR EXISTS (SELECT 1 FROM conversation_message_details d WHERE d.conversation_id=c.id AND instr(lower(d.content),lower(?))>0)) ORDER BY m.updated_at DESC,c.id LIMIT 200""",(g.identity[0],state,state,int(state=="archived"),term,term,term,term)).fetchall()
            return jsonify(conversations=[{**dict(row),"tags":json.loads(row["tags"])} for row in rows])

    @app.patch("/api/conversations/<cid>/organization")
    @admin
    def organize(cid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or not d or set(d)-{"folder","tags","trash","revision"}: return jsonify(error="Invalid update"),400
        if "revision" in d and (type(d["revision"]) is not int or d["revision"]<1): return jsonify(error="Invalid revision"),400
        folder,tags,trash=d.get("folder"),d.get("tags"),d.get("trash")
        if "folder" in d and (not isinstance(folder,str) or len(folder)>80): return jsonify(error="Invalid folder"),400
        if "tags" in d and (not isinstance(tags,list) or len(tags)>12 or any(not isinstance(t,str) or not 1<=len(t.strip())<=40 for t in tags)): return jsonify(error="Invalid tags"),400
        if "trash" in d and type(trash) is not bool: return jsonify(error="Invalid trash state"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            row=con.execute("SELECT c.archived,m.deleted_at,m.revision FROM conversations c JOIN conversation_metadata m ON m.conversation_id=c.id WHERE c.id=?",(cid,)).fetchone()
            if not row: return jsonify(error="Not found"),404
            if "revision" in d and d["revision"]!=row[2]: return jsonify(error="Revision conflict"),409
            con.execute("INSERT OR IGNORE INTO conversation_organization(conversation_id) VALUES (?)",(cid,))
            con.execute("UPDATE conversation_organization SET folder=COALESCE(?,folder),tags=COALESCE(?,tags) WHERE conversation_id=?",(folder.strip() if folder is not None else None,json.dumps(list(dict.fromkeys(t.strip() for t in tags))) if tags is not None else None,cid))
            if trash is True and row[1] is None:
                con.execute("UPDATE conversation_organization SET previous_archived=? WHERE conversation_id=?",(row[0],cid))
                con.execute("UPDATE conversations SET archived=1 WHERE id=?",(cid,))
                con.execute("UPDATE conversation_metadata SET deleted_at=CURRENT_TIMESTAMP WHERE conversation_id=?",(cid,))
                con.execute("UPDATE messaging_jobs SET status='cancelled' WHERE conversation_id=? AND status IN ('queued','processing')",(cid,))
            elif trash is False and row[1] is not None:
                con.execute("UPDATE conversations SET archived=(SELECT previous_archived FROM conversation_organization WHERE conversation_id=?) WHERE id=?",(cid,cid))
                con.execute("UPDATE conversation_metadata SET deleted_at=NULL WHERE conversation_id=?",(cid,))
            con.execute("UPDATE conversation_metadata SET updated_at=CURRENT_TIMESTAMP,revision=revision+1 WHERE conversation_id=?",(cid,))
        return jsonify(id=cid)

    @app.get("/api/conversations/<cid>/export")
    @admin
    def export_conversation(cid):
        with closing(db()) as con:
            con.row_factory=sqlite3.Row
            row=con.execute("SELECT id,title,created_at,archived FROM conversations WHERE id=?",(cid,)).fetchone()
            if not row: return jsonify(error="Not found"),404
            messages=[dict(m) for m in con.execute("SELECT * FROM conversation_message_details WHERE conversation_id=? ORDER BY created_at,id LIMIT 2001",(cid,))]
            if len(messages)>2000: return jsonify(error="Export exceeds 2000 messages"),409
            response=jsonify(conversation=dict(row),messages=messages)
            response.headers["Content-Disposition"]="attachment; filename=conversation.json"
            return response

from contextlib import closing
import sqlite3, secrets
from flask import jsonify, request, g
from backend.repositories.conversation_repository import fork
from backend.repositories.message_repository import enqueue
from private_ai.communication.conversational_intelligence import interpret

def install(app,db,admin):
    @app.get("/api/conversations/<cid>/records")
    @admin
    def message_records(cid):
        with closing(db()) as con:
            con.row_factory=sqlite3.Row
            if not con.execute("SELECT 1 FROM conversations WHERE id=?",(cid,)).fetchone():
                return jsonify(error="Conversation not found"),404
            return jsonify(messages=[dict(r) for r in con.execute("SELECT * FROM conversation_message_details WHERE conversation_id=? ORDER BY created_at,id LIMIT 200",(cid,))])

    @app.get("/api/conversations/<cid>/versions")
    @admin
    def message_versions(cid):
        with closing(db()) as con:
            con.row_factory=sqlite3.Row
            if not con.execute("SELECT 1 FROM conversations WHERE id=?",(cid,)).fetchone():
                return jsonify(error="Conversation not found"),404
            return jsonify(versions=[dict(r) for r in con.execute("SELECT conversation_id,source_conversation_id,source_request_id,action,created_at FROM conversation_branches WHERE source_conversation_id=? OR conversation_id=? ORDER BY created_at DESC LIMIT 200",(cid,cid))])

    @app.post("/api/conversations/<cid>/fork")
    @admin
    def fork_message(cid):
        data=request.get_json(silent=True)
        if not isinstance(data,dict): return jsonify(error="Invalid request"),400
        action,rid,replacement=data.get("action"),data.get("request_id"),data.get("prompt")
        if action not in ("branch","edit","regenerate") or not isinstance(rid,str): return jsonify(error="Invalid action"),400
        if action=="edit" and (not isinstance(replacement,str) or not 1<=len(replacement.strip())<=2000): return jsonify(error="Invalid prompt"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if action!="branch" and con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]:
                    return jsonify(error="AI paused"),409
                if action!="branch" and con.execute("""SELECT 1 FROM communications c JOIN conversation_messages m
                    ON m.request_id=c.request_id WHERE m.conversation_id=? AND c.request_id=? AND c.peer_sender IS NOT NULL""",(cid,rid)).fetchone():
                    return jsonify(error="Peer replies can only be branched as saved history"),409
                result=fork(con,cid,rid,g.identity[0],action,replacement.strip() if action=="edit" else None)
                if not result: return jsonify(error="Source unavailable"),404
                new,prompt=result
                job=None
                if action!="branch":
                    if not 1<=len(prompt)<=2000 or interpret(prompt)["confirmation_required"]:
                        raise ValueError("Prompt requires review or exceeds limit")
                    personality=con.execute("SELECT personality FROM communications WHERE request_id=?",(rid,)).fetchone()[0]
                    job=enqueue(con,g.identity[0],new,secrets.token_hex(16),prompt,personality)
                return jsonify(id=new,job=job),201
        except ValueError as exc:
            return jsonify(error=str(exc)),400

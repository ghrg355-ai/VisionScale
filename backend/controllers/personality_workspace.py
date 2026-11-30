"""Admin-only personality memory and bounded streaming chat."""
import json
from contextlib import closing
from flask import jsonify, request, g, Response, stream_with_context
from private_ai.personalities import workspace as w
from security.authentication import identity
from security.private_scope import is_main_admin

def active(con,account):
    return is_main_admin(con,account) and bool(con.execute("SELECT 1 FROM ai_control c JOIN ai_admin_identity a ON a.id=1 JOIN ai_admin_permissions p ON p.capability='conversation_assistance' AND p.enabled=1 WHERE c.id=1 AND c.paused=0 AND a.enabled=1").fetchone())

def install(app,db,admin,selected_model):
    def authorized(con,account):
        user=identity(con)
        return user is not None and user[0]==account and active(con,account)

    @app.get("/api/ai/personality-workspace")
    @admin
    def personality_workspace():
        with closing(db()) as con:
            con.execute("BEGIN")
            account=g.identity[0]
            p=w.selection(con,account)
            return jsonify(selected=p,context=w.context(con,account,p) if p else None,notes=w.notes(con,account),retention=w.retention(con,account),enabled=active(con,account))

    @app.put("/api/ai/personality-workspace/selection")
    @admin
    def personality_select():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"personality"}: return jsonify(error="Invalid selection"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                w.select(con,g.identity[0],d["personality"])
        except ValueError: return jsonify(error="Invalid selection"),400
        return jsonify(selected=d["personality"])

    @app.post("/api/ai/personality-workspace/notes")
    @admin
    def personality_note():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"scope","body"}: return jsonify(error="Invalid note"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                key=w.note(con,g.identity[0],d["scope"],d["body"])
        except ValueError: return jsonify(error="Invalid note or limit reached"),400
        return jsonify(id=key),201

    @app.route("/api/ai/personality-workspace/notes/<int:key>",methods=["PATCH","DELETE"])
    @admin
    def personality_note_change(key):
        d=request.get_json(silent=True)
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if request.method=="DELETE":
                    if d!={"confirmed":True}: return jsonify(error="Confirmation required"),400
                    ok=w.delete_note(con,g.identity[0],key)
                else:
                    if not isinstance(d,dict) or set(d)!={"scope","body"}: return jsonify(error="Invalid note"),400
                    ok=w.edit_note(con,g.identity[0],key,d["scope"],d["body"])
        except ValueError: return jsonify(error="Invalid note"),400
        return (jsonify(status="saved"),200) if ok else (jsonify(error="Note unavailable"),404)

    @app.put("/api/ai/personality-workspace/retention")
    @admin
    def personality_retention():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"months","confirmed"} or d["confirmed"] is not True: return jsonify(error="Confirmation required"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                removed=w.set_retention(con,g.identity[0],d["months"])
        except ValueError: return jsonify(error="Invalid retention"),400
        return jsonify(removed=removed,months=d["months"])

    @app.post("/api/ai/personality-workspace/clear")
    @admin
    def personality_clear():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"personality","confirmed"} or d["confirmed"] is not True: return jsonify(error="Confirmation required"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                removed=w.clear_history(con,g.identity[0],d["personality"])
        except ValueError: return jsonify(error="Invalid personality"),400
        return jsonify(removed=removed)

    @app.post("/api/ai/personality-workspace/cancel")
    @admin
    def personality_cancel():
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            w.invalidate(con,g.identity[0])
        return jsonify(status="cancellation_requested")

    def exchange(account,p,prompt):
        token=None
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if not authorized(con,account) or w.selection(con,account)!=p:
                    yield {"type":"error","message":"AI unavailable or selection changed"}; return
                token=w.begin(con,account)
                if not token:
                    yield {"type":"error","message":"An existing request is still running"}; return
                w.cleanup(con,account)
                prior=w.context(con,account,p)
                model=selected_model(con)
            def valid(con):
                return authorized(con,account) and w.current(con,account,token) and w.selection(con,account)==p and selected_model(con)==model
            text=""
            with closing(w.stream(p,prompt,model,prior)) as chunks:
                for chunk in chunks:
                    with closing(db()) as con:
                        if not valid(con):
                            yield {"type":"error","message":"Request cancelled or authorization changed"}; return
                    text+=chunk
                    yield {"type":"delta","text":chunk}
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if not valid(con):
                    yield {"type":"error","message":"Request no longer active"}; return
                w.save_exchange(con,account,p,prompt,text)
                w.release(con,account,token)
            yield {"type":"done","personality":p,"execution_authorized":False}
        except Exception:
            yield {"type":"error","message":"Local model unavailable or interrupted"}
        finally:
            if token:
                with closing(db()) as con, con: w.release(con,account,token)

    @app.post("/api/ai/personality-workspace/chat")
    @admin
    def personality_chat():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"personality","prompt"} or d["personality"] not in ("male","female") or not isinstance(d["prompt"],str) or not 1<=len(d["prompt"].strip())<=2000: return jsonify(error="Invalid request"),400
        account=g.identity[0]
        p,prompt=d["personality"],d["prompt"]
        if request.args.get("stream")=="1":
            @stream_with_context
            def events():
                with closing(exchange(account,p,prompt)) as records:
                    for item in records: yield json.dumps(item,ensure_ascii=False)+"\n"
            return Response(events(),mimetype="application/x-ndjson",headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})
        text=""
        with closing(exchange(account,p,prompt)) as records:
            for item in records:
                if item["type"]=="error": return jsonify(error=item["message"]),409
                if item["type"]=="delta": text+=item["text"]
                if item["type"]=="done": return jsonify(personality=p,message=text,execution_authorized=False)
        return jsonify(error="Incomplete exchange"),503

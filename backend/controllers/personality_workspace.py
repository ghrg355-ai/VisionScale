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


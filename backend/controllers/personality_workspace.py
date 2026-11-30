"""Private admin-only local personality communication."""
from contextlib import closing
from flask import jsonify, request, g
from private_ai.personalities import workspace as w
from security.private_scope import is_main_admin

def active(con,account):
    return is_main_admin(con,account) and bool(con.execute("SELECT 1 FROM ai_control c JOIN ai_admin_identity a ON a.id=1 WHERE c.id=1 AND c.paused=0 AND a.enabled=1").fetchone())

def install(app,db,admin,selected_model):
    @app.get("/api/ai/personality-workspace")
    @admin
    def personality_workspace():
        with closing(db()) as con:
            p=w.selection(con,g.identity[0])
            return jsonify(selected=p,context=w.context(con,g.identity[0],p) if p else None)

    @app.put("/api/ai/personality-workspace/selection")
    @admin
    def personality_select():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"personality"}: return jsonify(error="Invalid selection"),400
        try:
            with closing(db()) as con, con:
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
                key=w.note(con,g.identity[0],d["scope"],d["body"])
        except ValueError: return jsonify(error="Invalid note"),400
        return jsonify(id=key),201

    @app.post("/api/ai/personality-workspace/chat")
    @admin
    def personality_chat():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"personality","prompt"} or not isinstance(d["prompt"],str) or not 1<=len(d["prompt"].strip())<=2000: return jsonify(error="Invalid request"),400
        account=g.identity[0]
        with closing(db()) as con:
            if not active(con,account): return jsonify(error="AI unavailable"),503
            p=w.selection(con,account)
            if p is None or p!=d["personality"]: return jsonify(error="Select personality first"),409
            prior=w.context(con,account,p)
            model=selected_model(con)
        try: result=w.generate(p,d["prompt"],model,prior)
        except Exception: return jsonify(error="Local model unavailable"),503
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not active(con,account) or w.selection(con,account)!=p: return jsonify(error="Request no longer active"),409
            w.save_exchange(con,account,p,d["prompt"],result)
        return jsonify(personality=p,message=result,execution_authorized=False)

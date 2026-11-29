from contextlib import closing
from flask import g,request,jsonify
from private_ai.learning.skill_recovery import prepare_rollback

def install(app,db,admin):
    @app.post("/api/research/skill-proposals/<pid>/rollback")
    @admin
    def skill_rollback(pid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirm") is not True:
            return jsonify(error="Explicit rollback confirmation required"),400
        try:
            with closing(db()) as con:
                new_id=prepare_rollback(con,str(g.identity[0]),pid,d.get("proposal_sha256"),d.get("latest_proposal_id"),d.get("note"))
            return jsonify(id=new_id,status="draft",installed=False),201
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,KeyError,TypeError):
            return jsonify(error="Invalid or stale rollback request"),409

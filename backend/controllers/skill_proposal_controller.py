from contextlib import closing
from flask import g,request,jsonify
from private_ai.learning.skill_proposals import generate_proposal,get_proposal

def install(app,db,admin,generate):
    @app.route("/api/research/skill-proposals",methods=["GET","POST"])
    @admin
    def skill_proposals():
        owner=str(g.identity[0])
        if request.method=="GET":
            with closing(db()) as con:
                rows=con.execute("SELECT id,skill_name,version,status,created_at FROM research_skill_proposals WHERE owner_id=? ORDER BY created_at DESC,id DESC LIMIT 100",(owner,))
                return jsonify(proposals=[dict(zip(("id","skill_name","version","status","created_at"),r)) for r in rows])
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirm") is not True:
            return jsonify(error="Explicit generation confirmation required"),400
        try:
            with closing(db()) as con:
                if con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]:
                    return jsonify(error="Private AI paused"),503
                pid=generate_proposal(con,owner,d.get("draft_id"),d.get("report_sha256"),
                                      d.get("skill_name"),d.get("objective"),generate,d.get("parent_id"))
            return jsonify(id=pid,status="draft"),201
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError):
            return jsonify(error="Invalid research or model proposal"),400
        except (OSError,RuntimeError):
            return jsonify(error="Local model unavailable"),503

    @app.get("/api/research/skill-proposals/<pid>")
    @admin
    def skill_proposal(pid):
        try:
            with closing(db()) as con:
                result=get_proposal(con,str(g.identity[0]),pid)
            return jsonify(result) if result else (jsonify(error="Proposal unavailable"),404)
        except ValueError:
            return jsonify(error="Proposal integrity failure"),409

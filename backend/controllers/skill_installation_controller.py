from contextlib import closing
from flask import g,request,jsonify
from private_ai.learning.skill_installation import install_skill,set_enabled,inventory,execute_skill

def install(app,db,admin):
    @app.route("/api/research/skill-installations",methods=["GET","POST"])
    @admin
    def skill_installations():
        owner=str(g.identity[0])
        try:
            with closing(db()) as con:
                if request.method=="GET":
                    return jsonify(installations=inventory(con,owner))
                d=request.get_json(silent=True)
                if not isinstance(d,dict) or d.get("confirm") is not True or type(d.get("review_id")) is not int:
                    return jsonify(error="Explicit installation confirmation required"),400
                iid=install_skill(con,owner,d.get("proposal_id"),d["review_id"])
                return jsonify(id=iid),201
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Invalid or stale installation request"),409

    @app.patch("/api/research/skill-installations/<iid>")
    @admin
    def skill_activation(iid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirm") is not True:
            return jsonify(error="Explicit confirmation required"),400
        try:
            with closing(db()) as con:
                set_enabled(con,str(g.identity[0]),iid,d.get("enabled"))
            return jsonify(status="updated")
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Invalid or stale installation"),409

    @app.post("/api/research/skill-installations/<iid>/run")
    @admin
    def skill_run(iid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirm") is not True:
            return jsonify(error="Explicit execution confirmation required"),400
        try:
            with closing(db()) as con:
                if con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]:
                    return jsonify(error="Private AI paused"),503
                result=execute_skill(con,str(g.identity[0]),iid,d.get("input"))
            return jsonify(output=result)
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Skill unavailable or invalid input"),409

from contextlib import closing
from flask import g,request,jsonify
from private_ai.learning.skill_installation import install_skill,set_enabled,inventory,execute_skill,SkillPaused

from private_ai.learning.skill_capabilities import capability_contract
from private_ai.learning.skill_policies import get_policy,update_policy,get_policy_history
from private_ai.research.job_queue import active_admin

def install(app,db,admin):
    @app.get("/api/research/skill-capabilities")
    @admin
    def skill_capabilities():
        with closing(db()) as con:
            if not active_admin(con,str(g.identity[0])):
                return jsonify(error="Forbidden"),403
        return jsonify(capability_contract())

    @app.route("/api/research/skill-policies/<name>",methods=["GET","PATCH"])
    @admin
    def skill_policy(name):
        owner=str(g.identity[0])
        try:
            with closing(db()) as con:
                if request.method=="GET":
                    return jsonify(get_policy(con,owner,name))
                d=request.get_json(silent=True)
                if not isinstance(d,dict) or d.get("confirm") is not True:
                    return jsonify(error="Explicit policy confirmation required"),400
                return jsonify(update_policy(con,owner,name,d.get("policy"),d.get("expected_revision")))
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Invalid or stale skill policy"),409

    @app.get("/api/research/skill-policies/<name>/history")
    @admin
    def skill_policy_history(name):
        try:
            with closing(db()) as con:
                return jsonify(history=get_policy_history(con,str(g.identity[0]),name))
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Invalid or unavailable skill policy"),409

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
        except SkillPaused:
            return jsonify(error="Private AI paused or unavailable"),503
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
        except SkillPaused:
            return jsonify(error="Private AI paused or unavailable"),503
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
                result=execute_skill(con,str(g.identity[0]),iid,d.get("input"))
            return jsonify(output=result)
        except SkillPaused:
            return jsonify(error="Private AI paused or unavailable"),503
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Skill unavailable or invalid input"),409

from contextlib import closing
from flask import g,request,jsonify
from private_ai.learning.skill_review import review,history,current_approval

def install(app,db,admin):
    @app.route("/api/research/skill-proposals/<pid>/reviews",methods=["GET","POST"])
    @admin
    def skill_reviews(pid):
        owner=str(g.identity[0])
        try:
            with closing(db()) as con:
                if not con.execute("SELECT 1 FROM research_skill_proposals WHERE owner_id=? AND id=?",(owner,pid)).fetchone():
                    return jsonify(error="Proposal unavailable"),404
                if request.method=="GET":
                    return jsonify(reviews=history(con,owner,pid),approval=current_approval(con,owner,pid))
                d=request.get_json(silent=True)
                if not isinstance(d,dict) or d.get("confirm") is not True:
                    return jsonify(error="Explicit review confirmation required"),400
                rid=review(con,owner,pid,d.get("proposal_sha256"),d.get("decision"),d.get("note"),
                           test_run_id=d.get("test_run_id"),test_report_sha256=d.get("test_report_sha256"),
                           artifact_sha256=d.get("artifact_sha256"),acknowledge_scope=d.get("acknowledge_scope",False))
                return jsonify(id=rid,installed=False),201
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Invalid or stale review"),409

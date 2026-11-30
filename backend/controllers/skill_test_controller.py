from contextlib import closing
from flask import g,request,jsonify
from private_ai.learning.skill_test_store import create_test_run,get_test_run,create_corrected_test,CorrectionPaused

def install(app,db,admin,generate=None):
    @app.post("/api/research/skill-proposals/<pid>/tests")
    @admin
    def skill_test_create(pid):
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or data.get("confirm") is not True:
            return jsonify(error="Explicit test confirmation required"),400
        try:
            with closing(db()) as con:
                rid=create_test_run(con,str(g.identity[0]),pid,data.get("proposal_sha256"),data.get("artifact"))
            return jsonify(id=rid),201
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except ValueError:
            return jsonify(error="Invalid or stale test request"),400

    @app.post("/api/research/skill-proposals/<pid>/corrections")
    @admin
    def skill_correction(pid):
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or data.get("confirm") is not True:
            return jsonify(error="Explicit correction confirmation required"),400
        try:
            with closing(db()) as con:
                rid=create_corrected_test(con,str(g.identity[0]),pid,data.get("proposal_sha256"),
                                          data.get("test_run_id"),data.get("test_report_sha256"),generate)
            return jsonify(id=rid,approval_required=True,installation_allowed=False),201
        except CorrectionPaused:
            return jsonify(error="Private AI paused"),503
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,TypeError):
            return jsonify(error="Invalid correction request"),400
        except (OSError,RuntimeError):
            return jsonify(error="Local model unavailable"),503

    @app.get("/api/research/skill-tests/<rid>")
    @admin
    def skill_test_get(rid):
        try:
            with closing(db()) as con:
                result=get_test_run(con,str(g.identity[0]),rid)
            return jsonify(result) if result else (jsonify(error="Test unavailable"),404)
        except ValueError:
            return jsonify(error="Test integrity failure"),409

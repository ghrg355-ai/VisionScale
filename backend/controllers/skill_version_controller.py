from contextlib import closing
from flask import g,request,jsonify
from private_ai.learning.skill_versions import versions,compare_versions

def install(app,db,admin):
    @app.get("/api/research/skill-versions")
    @admin
    def skill_versions():
        try:
            with closing(db()) as con:
                return jsonify(versions=versions(con,str(g.identity[0]),request.args.get("name")))
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,KeyError,TypeError):
            return jsonify(error="Version unavailable"),409

    @app.get("/api/research/skill-versions/compare")
    @admin
    def skill_version_compare():
        try:
            with closing(db()) as con:
                return jsonify(compare_versions(con,str(g.identity[0]),request.args.get("from"),request.args.get("to")))
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except (ValueError,KeyError,TypeError):
            return jsonify(error="Version comparison unavailable"),409

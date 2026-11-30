"""Read-only administrator view of the two-personality shared policy."""
from contextlib import closing
from flask import jsonify
from private_ai.personalities.registry import registry
from security.admin_hierarchy import CAPABILITIES


def install(app, db, admin, selected_model):
    @app.get("/api/ai/personalities")
    @admin
    def personality_registry():
        with closing(db()) as con:
            con.execute("BEGIN")
            result = registry(con, selected_model(con), CAPABILITIES)
        response = jsonify(result)
        response.headers["Cache-Control"] = "no-store"
        return response

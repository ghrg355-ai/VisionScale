from contextlib import closing
from flask import jsonify, request
from database.recovery import verify

def install(app,db,admin):
    @app.get("/api/database/integrity")
    @admin
    def database_integrity():
        with closing(db()) as con:
            try: verify(con)
            except ValueError: return jsonify(status="failed"),503
            return jsonify(status="ok")

    @app.get("/api/conversations/<cid>/revision")
    @admin
    def conversation_revision(cid):
        with closing(db()) as con:
            row=con.execute("SELECT revision,updated_at,deleted_at FROM conversation_metadata WHERE conversation_id=?",(cid,)).fetchone()
            if not row: return jsonify(error="Not found"),404
            return jsonify(revision=row[0],updated_at=row[1],deleted=bool(row[2]))

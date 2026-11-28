"""Administrator-managed advisory assistant registry."""
import re, sqlite3
from contextlib import closing
from flask import jsonify, request, g
ASSISTANTS={"programming":"Programming","research":"Research","math":"Mathematics","education":"Education","finance":"Reasoning","image":"Image","video":"Video","voice":"Voice","music":"Music","animation":"Animation","architecture":"3D","automation":"Automation"}

def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS specialized_assistants (id TEXT PRIMARY KEY, department TEXT NOT NULL REFERENCES departments(name), model TEXT NOT NULL DEFAULT '', enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)))")
    con.executemany("INSERT OR IGNORE INTO specialized_assistants(id,department) VALUES (?,?)",ASSISTANTS.items())
    con.execute("CREATE TABLE IF NOT EXISTS assistant_selection(account_id INTEGER PRIMARY KEY REFERENCES auth_accounts(id), assistant_id TEXT REFERENCES specialized_assistants(id))")

def install(app,db,admin):
    @app.get("/api/specialized-assistants")
    @admin
    def registry():
        with closing(db()) as con:
            con.row_factory=sqlite3.Row
            rows=con.execute("SELECT a.*,d.enabled AS department_enabled FROM specialized_assistants a JOIN departments d ON d.name=a.department ORDER BY a.id")
            selected=con.execute("SELECT assistant_id FROM assistant_selection WHERE account_id=?",(g.identity[0],)).fetchone()
            return jsonify(assistants=[dict(r) for r in rows],selected=selected[0] if selected else None)
    @app.patch("/api/specialized-assistants/<aid>")
    @admin
    def configure(aid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"model","enabled"} or type(d["enabled"]) is not bool or not isinstance(d["model"],str) or not re.fullmatch(r"[a-zA-Z0-9_.:/-]{0,120}",d["model"]):
            return jsonify(error="Invalid configuration"),400
        with closing(db()) as con, con:
            if not con.execute("UPDATE specialized_assistants SET model=?,enabled=? WHERE id=?",(d["model"],d["enabled"],aid)).rowcount: return jsonify(error="Not found"),404
        return jsonify(id=aid)
    @app.put("/api/specialized-assistants/selection")
    @admin
    def select_assistant():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"id"} or (d["id"] is not None and not isinstance(d["id"],str)): return jsonify(error="Invalid selection"),400
        aid=d["id"]
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if aid is not None and not con.execute("SELECT 1 FROM specialized_assistants a JOIN departments d ON d.name=a.department WHERE a.id=? AND a.enabled=1 AND d.enabled=1",(aid,)).fetchone(): return jsonify(error="Assistant unavailable"),409
            con.execute("INSERT INTO assistant_selection(account_id,assistant_id) VALUES (?,?) ON CONFLICT(account_id) DO UPDATE SET assistant_id=excluded.assistant_id",(g.identity[0],aid))
        return jsonify(selected=aid)

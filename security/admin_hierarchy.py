"""Singleton administrator authority; AI has no browser credentials."""
from contextlib import closing
from flask import jsonify, request, g
import json
CAPABILITIES=("research","draft_update","diagnostics","conversation_assistance")
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS main_admin_identity (id INTEGER PRIMARY KEY CHECK(id=1), account_id INTEGER UNIQUE NOT NULL REFERENCES auth_accounts(id))")
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_identity (id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)))")
    con.execute("INSERT OR IGNORE INTO ai_admin_identity(id) VALUES (1)")
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_permissions (capability TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)))")
    con.executemany("INSERT OR IGNORE INTO ai_admin_permissions(capability) VALUES (?)",[(c,) for c in CAPABILITIES])
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_approvals (id INTEGER PRIMARY KEY, capability TEXT NOT NULL REFERENCES ai_admin_permissions(capability), instruction TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')), requested_by INTEGER NOT NULL REFERENCES auth_accounts(id), reviewed_by INTEGER REFERENCES auth_accounts(id))")
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_audit (id INTEGER PRIMARY KEY, actor TEXT NOT NULL, event TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("INSERT OR IGNORE INTO main_admin_identity SELECT 1,MIN(id) FROM auth_accounts WHERE role='admin' AND disabled=0 HAVING COUNT(*)=1")
    con.execute("UPDATE conversation_metadata SET owner_account_id=(SELECT account_id FROM main_admin_identity) WHERE owner_account_id IS NULL AND EXISTS (SELECT 1 FROM main_admin_identity)")
def audit(con,event,detail):
    con.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('main_admin',?,?)",(event,json.dumps(detail)))
def permitted(con,capability):
    return bool(con.execute("SELECT 1 FROM ai_admin_identity a JOIN ai_admin_permissions p ON p.capability=? WHERE a.id=1 AND a.enabled=1 AND p.enabled=1",(capability,)).fetchone())
def install(app,db,admin):
    @app.get("/api/administration/hierarchy")
    @admin
    def hierarchy():
        with closing(db()) as con:
            return jsonify(main_admin=g.identity[0],ai_admin={"identity":"central_private_ai","enabled":bool(con.execute("SELECT enabled FROM ai_admin_identity").fetchone()[0]),"permissions":dict(con.execute("SELECT capability,enabled FROM ai_admin_permissions"))})
    @app.patch("/api/administration/ai")
    @admin
    def configure():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"enabled","permissions"} or type(d["enabled"]) is not bool or not isinstance(d["permissions"],dict) or any(k not in CAPABILITIES or type(v) is not bool for k,v in d["permissions"].items()): return jsonify(error="Invalid configuration"),400
        with closing(db()) as con, con:
            con.execute("UPDATE ai_admin_identity SET enabled=?",(d["enabled"],))
            con.executemany("UPDATE ai_admin_permissions SET enabled=? WHERE capability=?",[(v,k) for k,v in d["permissions"].items()])
            audit(con,"configuration",d)
        return jsonify(status="saved")
    @app.post("/api/administration/approvals")
    @admin
    def propose():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("capability") not in CAPABILITIES or not isinstance(d.get("instruction"),str) or not 1<=len(d["instruction"])<=2000: return jsonify(error="Invalid request"),400
        with closing(db()) as con, con:
            cur=con.execute("INSERT INTO ai_admin_approvals(capability,instruction,requested_by) VALUES (?,?,?)",(d["capability"],d["instruction"],g.identity[0]))
            audit(con,"approval_requested",{"id":cur.lastrowid})
            return jsonify(id=cur.lastrowid,status="pending"),201
    @app.patch("/api/administration/approvals/<int:aid>")
    @admin
    def review(aid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("status") not in ("approved","rejected"): return jsonify(error="Invalid decision"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            row=con.execute("SELECT capability FROM ai_admin_approvals WHERE id=? AND status='pending'",(aid,)).fetchone()
            if not row or (d["status"]=="approved" and not permitted(con,row[0])): return jsonify(error="Unavailable"),409
            con.execute("UPDATE ai_admin_approvals SET status=?,reviewed_by=? WHERE id=?",(d["status"],g.identity[0],aid))
            audit(con,"approval_reviewed",{"id":aid,"status":d["status"]})
        return jsonify(status=d["status"],executed=False)
    @app.get("/api/administration/audit")
    @admin
    def logs():
        with closing(db()) as con:
            return jsonify(events=[dict(zip(("id","actor","event","detail","created_at"),r)) for r in con.execute("SELECT * FROM ai_admin_audit ORDER BY id DESC LIMIT 100")])

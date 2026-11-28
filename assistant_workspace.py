"""Administrator chat workspace and non-executable change requests."""
from contextlib import closing
from flask import request, jsonify, render_template, g
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS assistant_requests(id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id), account_id INTEGER NOT NULL REFERENCES auth_accounts(id), kind TEXT NOT NULL, instruction TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
def install(app,db,admin):
    @app.get("/assistant")
    @admin
    def assistant_page():
        return render_template("assistant.html")
    @app.route("/api/assistant/requests",methods=["GET","POST"])
    @admin
    def assistant_requests():
        with closing(db()) as con, con:
            if request.method=="GET":
                rows=con.execute("SELECT id,conversation_id,kind,instruction,status,created_at FROM assistant_requests WHERE account_id=? ORDER BY id DESC LIMIT 100",(g.identity[0],))
                return jsonify(requests=[dict(zip(("id","conversation_id","kind","instruction","status","created_at"),row)) for row in rows])
            d=request.get_json(silent=True)
            if not isinstance(d,dict): return jsonify(error="Invalid request"),400
            cid,kind,instruction=d.get("conversation_id"),d.get("kind"),d.get("instruction")
            if not isinstance(cid,str) or len(cid)!=32 or kind not in ("learning","correction","update") or not isinstance(instruction,str) or not 1<=len(instruction.strip())<=2000:
                return jsonify(error="Invalid proposal"),400
            if not con.execute("SELECT 1 FROM conversations WHERE id=? AND archived=0",(cid,)).fetchone(): return jsonify(error="Conversation unavailable"),404
            if con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="AI paused"),503
            cur=con.execute("INSERT INTO assistant_requests(conversation_id,account_id,kind,instruction) VALUES (?,?,?,?)",(cid,g.identity[0],kind,instruction.strip()))
            return jsonify(id=cur.lastrowid,status="pending",execution_enabled=False),201
    @app.patch("/api/assistant/requests/<int:rid>")
    @admin
    def assistant_review(rid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("action") not in ("reviewed","rejected"): return jsonify(error="Invalid review"),400
        with closing(db()) as con, con:
            cur=con.execute("UPDATE assistant_requests SET status=? WHERE id=? AND account_id=? AND status='pending'",(d["action"],rid,g.identity[0]))
            if not cur.rowcount: return jsonify(error="Pending request unavailable"),404
        return jsonify(status=d["action"],execution_enabled=False)

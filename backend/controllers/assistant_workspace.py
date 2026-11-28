"""Administrator chat workspace and non-executable change requests."""
from contextlib import closing
from private_ai.communication.conversational_intelligence import interpret
import secrets, time
from flask import request, jsonify, render_template, g
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS assistant_requests(id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id), account_id INTEGER NOT NULL REFERENCES auth_accounts(id), kind TEXT NOT NULL, instruction TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS assistant_pins(account_id INTEGER NOT NULL REFERENCES auth_accounts(id), conversation_id TEXT NOT NULL REFERENCES conversations(id), PRIMARY KEY(account_id,conversation_id))")
    con.execute("CREATE TABLE IF NOT EXISTS assistant_intents(token TEXT PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES auth_accounts(id), conversation_id TEXT NOT NULL REFERENCES conversations(id), instruction TEXT NOT NULL, kind TEXT NOT NULL, expires INTEGER NOT NULL, consumed INTEGER NOT NULL DEFAULT 0)")
def install(app,db,admin):
    @app.post("/api/assistant/interpret")
    @admin
    def assistant_interpret():
        d=request.get_json(silent=True)
        if not isinstance(d,dict): return jsonify(error="Invalid instruction"),400
        cid=d.get("conversation_id")
        if not isinstance(cid,str) or len(cid)!=32: return jsonify(error="Invalid conversation"),400
        try: result=interpret(d.get("prompt"))
        except ValueError as exc: return jsonify(error=str(exc)),400
        with closing(db()) as con, con:
            if not con.execute("SELECT 1 FROM conversations WHERE id=? AND archived=0",(cid,)).fetchone(): return jsonify(error="Conversation unavailable"),404
            if con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="AI paused"),503
            if result["confirmation_required"]:
                token=secrets.token_urlsafe(32)
                now=int(time.time())
                con.execute("DELETE FROM assistant_intents WHERE expires<=?",(now,))
                con.execute("INSERT INTO assistant_intents(token,account_id,conversation_id,instruction,kind,expires) VALUES (?,?,?,?,?,?)",(token,g.identity[0],cid,d["prompt"],result["intent"],now+300))
                result["confirmation_token"]=token
        return jsonify(**result)
    @app.post("/api/assistant/confirm")
    @admin
    def assistant_confirm():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirmed") is not True or not isinstance(d.get("token"),str) or len(d["token"])>100: return jsonify(error="Explicit confirmation required"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            row=con.execute("SELECT conversation_id,instruction,kind FROM assistant_intents WHERE token=? AND account_id=? AND consumed=0 AND expires>?",(d["token"],g.identity[0],int(time.time()))).fetchone()
            if not row: return jsonify(error="Confirmation unavailable"),404
            cid,instruction,kind=row
            if not con.execute("SELECT 1 FROM conversations WHERE id=? AND archived=0",(cid,)).fetchone(): return jsonify(error="Conversation unavailable"),404
            if con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="AI paused"),503
            con.execute("UPDATE assistant_intents SET consumed=1 WHERE token=?",(d["token"],))
            cur=con.execute("INSERT INTO assistant_requests(conversation_id,account_id,kind,instruction) VALUES (?,?,?,?)",(cid,g.identity[0],kind,instruction))
            return jsonify(id=cur.lastrowid,status="pending",execution_enabled=False),201

    @app.route("/api/assistant/pins",methods=["GET","PATCH"])
    @admin
    def assistant_pins():
        with closing(db()) as con, con:
            uid=g.identity[0]
            if request.method=="GET":
                return jsonify(pins=[r[0] for r in con.execute("SELECT conversation_id FROM assistant_pins WHERE account_id=?",(uid,))])
            d=request.get_json(silent=True)
            if not isinstance(d,dict) or not isinstance(d.get("conversation_id"),str) or len(d["conversation_id"])!=32 or type(d.get("pinned")) is not bool:
                return jsonify(error="Invalid pin"),400
            cid=d["conversation_id"]
            if not con.execute("SELECT 1 FROM conversations WHERE id=?",(cid,)).fetchone():
                return jsonify(error="Conversation unavailable"),404
            if d["pinned"]:
                con.execute("INSERT OR IGNORE INTO assistant_pins VALUES (?,?)",(uid,cid))
            else:
                con.execute("DELETE FROM assistant_pins WHERE account_id=? AND conversation_id=?",(uid,cid))
            return jsonify(pinned=d["pinned"])

    @app.get("/assistant")
    @admin
    def assistant_page():
        return render_template("assistant/templates/assistant.html")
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

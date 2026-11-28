"""Authenticated queue, explicit processing, and finite SSE snapshots."""
import json
import re
from contextlib import closing
from flask import request, jsonify, g, Response, make_response
from backend.repositories.message_repository import enqueue, read
from private_ai.communication.conversational_intelligence import interpret

def install(app,db,admin,process_chat):
    @app.post("/api/messaging/jobs")
    @admin
    def enqueue_message():
        d=request.get_json(silent=True)
        if not isinstance(d,dict): return jsonify(error="Invalid payload"),400
        cid,client,prompt=(d.get(k) for k in ("conversation_id","client_id","prompt"))
        if not isinstance(cid,str) or not re.fullmatch("[a-f0-9]{32}",cid) or not isinstance(client,str) or not re.fullmatch("[a-zA-Z0-9_-]{16,80}",client) or not isinstance(prompt,str) or not 1<=len(prompt.strip())<=2000:
            return jsonify(error="Invalid message"),400
        if interpret(prompt)["confirmation_required"]: return jsonify(error="Use assistant confirmation workflow"),409
        with closing(db()) as con, con:
            if not con.execute("SELECT 1 FROM conversations WHERE id=? AND archived=0",(cid,)).fetchone(): return jsonify(error="Conversation unavailable"),404
            if con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="AI paused"),503
            job=enqueue(con,g.identity[0],cid,client,prompt)
            if job["prompt"]!=prompt or job["conversation_id"]!=cid: return jsonify(error="Client ID conflict"),409
        return jsonify(job=job),202

    @app.get("/api/messaging/jobs/<job>")
    @admin
    def get_message(job):
        with closing(db()) as con: row=read(con,g.identity[0],job)
        return jsonify(job=row) if row else (jsonify(error="Not found"),404)

    @app.get("/api/messaging/jobs/<job>/events")
    @admin
    def message_events(job):
        with closing(db()) as con: row=read(con,g.identity[0],job)
        if not row: return jsonify(error="Not found"),404
        return Response("event: message_status\ndata: "+json.dumps(row)+"\n\n",mimetype="text/event-stream",headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})

    @app.get("/api/messaging/jobs")
    @admin
    def list_messages():
        cid=request.args.get("conversation_id","")
        with closing(db()) as con:
            ids=con.execute("SELECT id FROM messaging_jobs WHERE account_id=? AND conversation_id=? ORDER BY created_at DESC,id DESC LIMIT 100",(g.identity[0],cid)).fetchall()
            rows=[read(con,g.identity[0],i[0]) for i in ids]
        return jsonify(jobs=rows)

    @app.post("/api/messaging/jobs/<job>/process")
    @admin
    def process_message(job):
        account=g.identity[0]
        with closing(db()) as con, con:
            changed=con.execute("UPDATE messaging_jobs SET status='processing',attempts=attempts+1,updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status='queued' AND attempts<3",(job,account)).rowcount
            row=read(con,account,job)
        if not row: return jsonify(error="Not found"),404
        if not changed: return jsonify(job=row),409
        try:
            response=make_response(process_chat(row["prompt"],row["conversation_id"]))
            data=response.get_json()
            status="completed" if response.status_code==200 and data.get("status")=="ok" else "failed"
            message=data.get("message",data.get("error","Processing failed"))
            request_id=data.get("request_id")
        except Exception:
            status,message,request_id="uncertain","Processing interrupted; manual review required",None
        with closing(db()) as con, con:
            con.execute("UPDATE messaging_jobs SET status=?,response=?,request_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=?",(status,message,request_id,job,account))
            row=read(con,account,job)
        return jsonify(job=row)

    @app.post("/api/messaging/jobs/<job>/retry")
    @admin
    def retry_message(job):
        with closing(db()) as con, con:
            changed=con.execute("UPDATE messaging_jobs SET status='queued',updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status='failed' AND request_id IS NULL AND attempts<3",(job,g.identity[0])).rowcount
            row=read(con,g.identity[0],job)
        if not row: return jsonify(error="Not found"),404
        return (jsonify(job=row),202) if changed else (jsonify(error="Retry requires manual review"),409)

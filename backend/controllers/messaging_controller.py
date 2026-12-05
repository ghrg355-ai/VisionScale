"""Authenticated queue, explicit processing, and finite SSE snapshots."""
import json
import re
import time
from backend.services.messaging_service import process
from security.authentication import identity
from contextlib import closing
from flask import request, jsonify, g, Response, stream_with_context
from backend.repositories.message_repository import enqueue, read
from private_ai.communication.conversational_intelligence import interpret
from private_ai.personalities.common_chat import active
from private_ai.learning.versioned_skill_registry import sync_bundled
from private_ai.personalities import everyday_skills as everyday, reusable_skills as reusable

def install(app,db,admin,process_chat):
    @app.get("/api/ai/everyday-skills")
    @admin
    def list_everyday_skills():
        with closing(db()) as con:
            approved=[dict(id=x["id"],name=x["name"],hint="Admin-approved reusable steps · advisory only")
                      for x in reusable.records(con,g.identity[0]) if x["status"]=="approved"]
            with con:
                con.execute("BEGIN IMMEDIATE")
                registry=sync_bundled(con,everyday.SKILLS)
            visible=[dict(item,**registry.get(item["id"],{})) for item in everyday.visible()]
            return jsonify(skills=visible+approved)

    @app.post("/api/messaging/jobs")
    @admin
    def enqueue_message():
        d=request.get_json(silent=True)
        if not isinstance(d,dict): return jsonify(error="Invalid payload"),400
        cid,client,prompt=(d.get(k) for k in ("conversation_id","client_id","prompt"))
        if not isinstance(cid,str) or not re.fullmatch("[a-f0-9]{32}",cid) or not isinstance(client,str) or not re.fullmatch("[a-zA-Z0-9_-]{16,80}",client) or not isinstance(prompt,str) or not 1<=len(prompt.strip())<=2000:
            return jsonify(error="Invalid message"),400
        personality=d.get("personality")
        if "personality" in d and personality not in ("male","female"): return jsonify(error="Invalid personality"),400
        skill=d.get("everyday_skill")
        if "everyday_skill" in d and (not isinstance(skill,str) or not(skill in everyday.SKILLS or re.fullmatch("recipe-[a-f0-9]{32}",skill)) or personality is None):
            return jsonify(error="Invalid everyday skill or recipient"),400
        if not skill and interpret(prompt)["confirmation_required"]: return jsonify(error="Use assistant confirmation workflow"),409
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not con.execute("SELECT 1 FROM conversations WHERE id=? AND archived=0",(cid,)).fetchone(): return jsonify(error="Conversation unavailable"),404
            if con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="AI paused"),503
            if personality is not None and not active(con,g.identity[0]): return jsonify(error="Conversation assistance disabled"),503
            if skill and skill.startswith("recipe-"):
                claim=reusable.read(con,g.identity[0],skill)
                if not claim or claim["status"]!="approved":
                    return jsonify(error="Reusable skill is not approved"),403
            prior=con.execute("SELECT id FROM messaging_jobs WHERE account_id=? AND client_id=?",(g.identity[0],client)).fetchone()
            if prior and everyday.for_job(con,prior[0])!=skill:
                return jsonify(error="Client ID conflict"),409
            job=enqueue(con,g.identity[0],cid,client,prompt,personality)
            if skill and prior is None:
                con.execute("INSERT INTO everyday_skill_jobs VALUES (?,?)",(job["id"],skill))
            if job["prompt"]!=prompt or job["conversation_id"]!=cid or job["personality"]!=personality: return jsonify(error="Client ID conflict"),409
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
        account=g.identity[0]
        @stream_with_context
        def events():
            previous=None
            for _ in range(15):
                with closing(db()) as con:
                    user=identity(con)
                    if not user or user[0]!=account or user[2]!="admin": return
                    current=read(con,account,job)
                if not current: return
                if current!=previous:
                    yield "event: message_status\ndata: "+json.dumps(current)+"\n\n"
                    previous=current
                else:
                    yield ": heartbeat\n\n"
                if current["status"] not in ("queued","processing"): return
                time.sleep(1)
        return Response(events(),mimetype="text/event-stream",headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})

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
        row,code=process(db,process_chat,account,job)
        return (jsonify(job=row),code) if row else (jsonify(error="Not found"),404)

    @app.post("/api/messaging/jobs/<job>/cancel")
    @admin
    def cancel_message(job):
        with closing(db()) as con, con:
            changed=con.execute("UPDATE messaging_jobs SET status='cancelled',updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status IN ('queued','processing')",(job,g.identity[0])).rowcount
            row=read(con,g.identity[0],job)
        if not row: return jsonify(error="Not found"),404
        return (jsonify(job=row),200) if changed else (jsonify(error="Job already terminal"),409)

    @app.post("/api/messaging/jobs/<job>/retry")
    @admin
    def retry_message(job):
        with closing(db()) as con, con:
            changed=con.execute("UPDATE messaging_jobs SET status='queued',updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=? AND status='failed' AND request_id IS NULL AND attempts<3 AND NOT EXISTS (SELECT 1 FROM peer_message_jobs p WHERE p.job_id=messaging_jobs.id)",(job,g.identity[0])).rowcount
            row=read(con,g.identity[0],job)
        if not row: return jsonify(error="Not found"),404
        return (jsonify(job=row),202) if changed else (jsonify(error="Retry requires manual review"),409)

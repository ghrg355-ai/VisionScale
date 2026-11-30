from contextlib import closing
from flask import g,request,jsonify
from private_ai.research.research_intent import suggest_intent
from private_ai.research.job_queue import enqueue,get_job,active_admin
from private_ai.research.read_snapshot import read_snapshot
from private_ai.research.task_history import list_jobs,stop_job
from private_ai.knowledge.reviewed_research import search_reviewed

def install(app,db,admin):
    @app.post("/api/research/command")
    @admin
    def research_command():
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid request"),400
        try:
            intent=suggest_intent(d.get("message"))
            if intent is None:
                return jsonify(error="No recognized research intent"),400
            if d.get("confirm") is not True:
                return jsonify(intent=intent,status="confirmation_required")
            owner=str(g.identity[0])
            with closing(db()) as con:
                if intent["command"]=="knowledge":
                    with read_snapshot(con):
                        if not active_admin(con,owner):
                            return jsonify(error="Forbidden"),403
                        return jsonify(entries=search_reviewed(con,owner,intent["topic"],limit=25))
                return jsonify(id=enqueue(con,owner,intent),status="queued"),202
        except ValueError:
            return jsonify(error="Invalid command or queue unavailable"),400
        except PermissionError:
            return jsonify(error="Forbidden"),403

    @app.get("/api/research/jobs")
    @admin
    def research_jobs():
        raw=request.args.get("limit","25")
        try:
            if not raw.isascii() or not raw.isdecimal() or len(raw)>3:
                raise ValueError("Invalid limit")
            with closing(db()) as con:
                jobs=list_jobs(con,str(g.identity[0]),status=request.args.get("status"),limit=int(raw))
            return jsonify(jobs=jobs)
        except ValueError:
            return jsonify(error="Invalid job filter"),400
        except PermissionError:
            return jsonify(error="Forbidden"),403

    @app.get("/api/research/jobs/<jid>")
    @admin
    def research_job(jid):
        owner=str(g.identity[0])
        with closing(db()) as con, read_snapshot(con):
            if not active_admin(con,owner):
                return jsonify(error="Forbidden"),403
            result=get_job(con,owner,jid)
        return jsonify(result) if result else (jsonify(error="Job unavailable"),404)

    @app.post("/api/research/jobs/<jid>/stop")
    @admin
    def stop_research_job(jid):
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or data.get("confirm") is not True:
            return jsonify(error="Explicit confirmation required"),400
        try:
            with closing(db()) as con:
                status=stop_job(con,str(g.identity[0]),jid)
            return jsonify(status=status) if status else (jsonify(error="Job unavailable"),404)
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except ValueError:
            return jsonify(error="Job already terminal"),409

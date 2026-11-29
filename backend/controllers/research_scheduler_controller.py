from contextlib import closing
from flask import g,request,jsonify
from private_ai.research.scheduler import create_schedule,list_schedules,change_status
from private_ai.research.job_queue import active_admin
from private_ai.research.read_snapshot import read_snapshot

def install(app,db,admin):
    @app.route("/api/research/schedules",methods=["GET","POST"])
    @admin
    def research_schedules():
        owner=str(g.identity[0])
        try:
            with closing(db()) as con:
                if request.method=="GET":
                    with read_snapshot(con):
                        if not active_admin(con,owner):
                            raise PermissionError("Administrator required")
                        return jsonify(schedules=list_schedules(con,owner))
                d=request.get_json(silent=True)
                if not isinstance(d,dict) or d.get("confirm") is not True:
                    return jsonify(error="Explicit confirmation required"),400
                if not isinstance(d.get("cadence"),str):
                    return jsonify(error="Invalid cadence"),400
                sid=create_schedule(con,owner,d.get("command"),d.get("topic"),d.get("cadence"),d.get("interval_seconds"))
                return jsonify(id=sid,status="active"),201
        except ValueError:
            return jsonify(error="Invalid schedule or capacity reached"),400
        except PermissionError:
            return jsonify(error="Forbidden"),403

    @app.patch("/api/research/schedules/<sid>")
    @admin
    def research_schedule_status(sid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirm") is not True:
            return jsonify(error="Explicit confirmation required"),400
        try:
            with closing(db()) as con:
                if not change_status(con,str(g.identity[0]),sid,d.get("action")):
                    return jsonify(error="Schedule unavailable"),404
            return jsonify(status="updated")
        except ValueError:
            return jsonify(error="Invalid action"),400
        except PermissionError:
            return jsonify(error="Forbidden"),403

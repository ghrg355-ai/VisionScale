"""Admin-only personality memory and bounded streaming chat."""
from contextlib import closing
import re
from flask import jsonify, request, g
from private_ai.personalities import workspace as w, collaboration as collab, upgrade_drafts as upgrades, upgrade_development as development, reusable_skills as reusable
from private_ai.personalities.common_chat import active, cancel_active
from private_ai.memory import shared_retention as shared

def install(app,db,admin,selected_model):
    @app.route("/api/conversations/<cid>/collaboration",methods=["GET","PUT"])
    @admin
    def collaboration_setting(cid):
        account=g.identity[0]
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE" if request.method=="PUT" else "BEGIN")
            if not collab.owned(con,cid,account): return jsonify(error="Conversation unavailable"),404
            if request.method=="GET":
                return jsonify(enabled=collab.enabled(con,cid))
            d=request.get_json(silent=True)
            if not isinstance(d,dict) or set(d)!={"enabled"} or type(d["enabled"]) is not bool:
                return jsonify(error="Boolean enabled required"),400
            cancelled=collab.set_enabled(con,cid,account,d["enabled"])
            return jsonify(enabled=d["enabled"],cancelled_jobs=cancelled)

    @app.post("/api/conversations/<cid>/collaboration/review")
    @admin
    def collaboration_review(cid):
        d=request.get_json(silent=True)
        source=d.get("request_id") if isinstance(d,dict) and set(d)=={"request_id"} else None
        if not isinstance(source,str) or not re.fullmatch("[a-f0-9]{32}",source):
            return jsonify(error="Invalid source reply"),400
        account=g.identity[0]
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not collab.owned(con,cid,account): return jsonify(error="Conversation unavailable"),404
            if not collab.enabled(con,cid) or not active(con,account):
                return jsonify(error="AI collaboration unavailable"),409
            job=collab.enqueue_peer(con,cid,account,source)
            if not job: return jsonify(error="Source reply unavailable"),404
            if job["status"] in ("cancelled","failed","uncertain"):
                return jsonify(error="Review is no longer active. Choose a new reply."),409
            return jsonify(job=job),202

    @app.route("/api/conversations/<cid>/upgrade-drafts",methods=["GET","POST"])
    @admin
    def upgrade_drafts(cid):
        account=g.identity[0]
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE" if request.method=="POST" else "BEGIN")
            if not collab.owned(con,cid,account,archive_ok=request.method=="GET"):
                return jsonify(error="Conversation unavailable"),404
            if request.method=="GET":
                return jsonify(drafts=upgrades.list_drafts(con,cid,account))
            d=request.get_json(silent=True)
            if not isinstance(d,dict) or set(d)!={"request_id","target","limits"}:
                return jsonify(error="Invalid draft"),400
            source,target,limits=d["request_id"],d["target"],d["limits"]
            if not isinstance(source,str) or not re.fullmatch("[a-f0-9]{32}",source) or not isinstance(target,str) or target not in upgrades.TARGETS or not isinstance(limits,str) or len(limits.strip())>2000:
                return jsonify(error="Invalid draft"),400
            if not collab.enabled(con,cid):
                return jsonify(error="Turn on AI collaboration to record a new draft"),409
            try:
                draft=upgrades.record(con,cid,account,source,target,limits.strip())
            except ValueError as exc:
                return jsonify(error=str(exc)),400
            return (jsonify(draft=draft),201) if draft else (jsonify(error="Peer review unavailable"),404)

    @app.post("/api/conversations/<cid>/upgrade-drafts/<did>/research")
    @admin
    def approve_upgrade_research(cid,did):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"digest","topic","hosts","confirm"} or d["confirm"] is not True:
            return jsonify(error="Explicit research-only confirmation required"),400
        account=g.identity[0]
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if not collab.owned(con,cid,account):
                    return jsonify(error="Conversation unavailable"),404
                job=upgrades.approve_research(con,cid,account,did,d["digest"],d["topic"],d["hosts"])
                return (jsonify(job_id=job,authorization="research_only"),202) if job else (jsonify(error="Draft unavailable"),404)
        except ValueError as exc:
            return jsonify(error=str(exc)),400
        except PermissionError:
            return jsonify(error="Research unavailable"),403

    @app.post("/api/conversations/<cid>/upgrade-drafts/<did>/development")
    @admin
    def prepare_upgrade_development(cid,did):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"digest","files","changes","tests","rollback"}:
            return jsonify(error="Invalid development plan"),400
        account=g.identity[0]
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if not collab.owned(con,cid,account):
                    return jsonify(error="Conversation unavailable"),404
                plan=development.create(con,cid,account,did,**d)
                return jsonify(plan=plan),201
        except ValueError as exc:
            return jsonify(error=str(exc)),400

    @app.post("/api/conversations/<cid>/upgrade-drafts/<did>/development/<pid>/decision")
    @admin
    def review_upgrade_development(cid,did,pid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"digest","decision","confirm"} or d["confirm"] is not True or d["decision"] not in ("approve","revoke"):
            return jsonify(error="Explicit development decision required"),400
        account=g.identity[0]
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if not collab.owned(con,cid,account) or not con.execute(
                    "SELECT 1 FROM ai_upgrade_chat_drafts WHERE id=? AND conversation_id=? AND account_id=?",(did,cid,account)).fetchone():
                    return jsonify(error="Draft unavailable"),404
                plan=development.decide(con,cid,account,did,pid,d["digest"],d["decision"])
                return jsonify(plan=plan,execution_queued=False)
        except ValueError as exc:
            return jsonify(error=str(exc)),400

    @app.route("/api/ai/reusable-skills",methods=["GET","POST"])
    @admin
    def reusable_skill_records():
        account=g.identity[0]
        if request.method=="GET":
            with closing(db()) as con:
                return jsonify(skills=reusable.records(con,account))
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"cid","source","name","steps","worked"}:
            return jsonify(error="Invalid reusable skill draft"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                draft=reusable.create(con,account,**d)
                return (jsonify(skill=draft),201) if draft else (jsonify(error="Completed chat response unavailable"),404)
        except ValueError as exc:
            return jsonify(error=str(exc)),400

    @app.post("/api/ai/reusable-skills/<key>/decision")
    @admin
    def reusable_skill_decision(key):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"digest","decision","confirm"} or d["confirm"] is not True or d["decision"] not in ("approve","revoke"):
            return jsonify(error="Explicit skill decision required"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                item=reusable.decide(con,g.identity[0],key,d["digest"],d["decision"])
                return jsonify(skill=item) if item else (jsonify(error="Skill unavailable"),404)
        except ValueError as exc:
            return jsonify(error=str(exc)),400

    @app.get("/api/ai/personality-workspace")
    @admin
    def personality_workspace():
        with closing(db()) as con:
            con.execute("BEGIN")
            account=g.identity[0]
            p=w.selection(con,account)
            return jsonify(selected=p,context=w.context(con,account,p) if p else None,notes=w.notes(con,account),retention=w.retention(con,account),enabled=active(con,account))

    @app.put("/api/ai/personality-workspace/selection")
    @admin
    def personality_select():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"personality"}: return jsonify(error="Invalid selection"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                w.select(con,g.identity[0],d["personality"])
        except ValueError: return jsonify(error="Invalid selection"),400
        return jsonify(selected=d["personality"])

    @app.post("/api/ai/personality-workspace/notes")
    @admin
    def personality_note():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"scope","body"}: return jsonify(error="Invalid note"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                key=w.note(con,g.identity[0],d["scope"],d["body"])
                cancel_active(con,g.identity[0])
        except ValueError: return jsonify(error="Invalid note or limit reached"),400
        return jsonify(id=key),201

    @app.route("/api/ai/personality-workspace/notes/<int:key>",methods=["PATCH","DELETE"])
    @admin
    def personality_note_change(key):
        d=request.get_json(silent=True)
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if request.method=="DELETE":
                    if d!={"confirmed":True}: return jsonify(error="Confirmation required"),400
                    ok=w.delete_note(con,g.identity[0],key)
                else:
                    if not isinstance(d,dict) or set(d)!={"scope","body"}: return jsonify(error="Invalid note"),400
                    ok=w.edit_note(con,g.identity[0],key,d["scope"],d["body"])
                if ok: cancel_active(con,g.identity[0])
        except ValueError: return jsonify(error="Invalid note"),400
        return (jsonify(status="saved"),200) if ok else (jsonify(error="Note unavailable"),404)

    @app.put("/api/ai/personality-workspace/retention")
    @admin
    def personality_retention():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"months","confirmed"} or d["confirmed"] is not True: return jsonify(error="Confirmation required"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                account=g.identity[0]
                shared.remember_cutoff(con,account)
                removed=w.set_retention(con,account,d["months"])
                shared.remember_cutoff(con,account)
                cancelled=shared.cancel_processing(con,account)
        except ValueError: return jsonify(error="Invalid retention"),400
        return jsonify(removed=removed,months=d["months"],cancelled_jobs=cancelled,shared_context_only=True)

    @app.post("/api/ai/personality-workspace/clear")
    @admin
    def personality_clear():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"personality","confirmed"} or d["confirmed"] is not True: return jsonify(error="Confirmation required"),400
        try:
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                account=g.identity[0]
                removed=w.clear_history(con,account,d["personality"])
                excluded=shared.clear(con,account,d["personality"])
                cancelled=shared.cancel_processing(con,account)
        except ValueError: return jsonify(error="Invalid personality"),400
        return jsonify(removed=removed,excluded_context=excluded,cancelled_jobs=cancelled,shared_records_preserved=True)

    @app.post("/api/ai/personality-workspace/cancel")
    @admin
    def personality_cancel():
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            w.invalidate(con,g.identity[0])
            cancelled=cancel_active(con,g.identity[0])
        return jsonify(status="cancellation_requested",cancelled_jobs=cancelled)


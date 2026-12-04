from contextlib import closing
import re
from private_ai.research.evidence_review import compare_claim
from flask import g, jsonify, request
from private_ai.knowledge.research_store import save_draft
from private_ai.research.read_snapshot import read_snapshot
from private_ai.research.job_queue import active_admin
from private_ai.knowledge.reviewed_research import (
    evidence_snapshot, categorize, search_drafts, approve_claim, search_reviewed, purge_old_drafts, revoke_knowledge)

def install(app,db,admin):
    def owner():
        return str(g.identity[0])

    @app.route("/api/research/drafts",methods=["GET","POST"])
    @admin
    def research_drafts():
        try:
            with closing(db()) as con:
                if request.method=="GET":
                    return jsonify(drafts=search_drafts(con,owner(),request.args.get("q",""),request.args.get("category")))
                d=request.get_json(silent=True)
                if not isinstance(d,dict):
                    return jsonify(error="Invalid request"),400
                return jsonify(id=save_draft(con,owner(),d.get("question"),d.get("sources"),d.get("proposals",[]))),201
        except ValueError:
            return jsonify(error="Invalid research draft"),400

    @app.route("/api/research/drafts/<draft_id>",methods=["GET","PATCH"])
    @admin
    def research_draft(draft_id):
        try:
            with closing(db()) as con:
                if request.method=="PATCH":
                    d=request.get_json(silent=True)
                    if not isinstance(d,dict):
                        return jsonify(error="Invalid request"),400
                    result=categorize(con,owner(),draft_id,d.get("category"))
                else:
                    result=evidence_snapshot(con,owner(),draft_id)
                if not result:
                    return jsonify(error="Draft unavailable"),404
                return jsonify(result=result)
        except ValueError:
            return jsonify(error="Invalid draft or evidence integrity failure"),400

    @app.get("/api/research/drafts/<draft_id>/comparison")
    @admin
    def research_evidence_comparison(draft_id):
        claim=request.args.get("claim","")
        if not re.fullmatch("[a-f0-9]{64}",claim):
            return jsonify(error="A saved claim ID is required"),400
        try:
            with closing(db()) as con, read_snapshot(con):
                if not active_admin(con,owner()):
                    return jsonify(error="Forbidden"),403
                snapshot=evidence_snapshot(con,owner(),draft_id)
                result=compare_claim(snapshot,claim) if snapshot else None
                return jsonify(comparison=result) if result else (jsonify(error="Saved claim unavailable"),404)
        except (ValueError,KeyError,TypeError):
            return jsonify(error="Evidence integrity check failed"),400

    @app.post("/api/research/drafts/<draft_id>/approve-claim")
    @admin
    def research_approve_claim(draft_id):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirm") is not True:
            return jsonify(error="Explicit approval required"),400
        try:
            with closing(db()) as con:
                kid=approve_claim(con,owner(),draft_id,d.get("candidate_id"),d.get("report_sha256"),
                                  d.get("review_note"),d.get("category"),d.get("parent_id"))
            return (jsonify(id=kid),201) if kid else (jsonify(error="Draft unavailable"),404)
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except ValueError:
            return jsonify(error="Invalid, duplicate or stale review"),400

    @app.get("/api/research/reviewed")
    @admin
    def research_reviewed():
        try:
            with closing(db()) as con, read_snapshot(con):
                if not active_admin(con,owner()):
                    return jsonify(error="Forbidden"),403
                raw_limit=request.args.get("limit","100")
                history=request.args.get("history","0")
                if not raw_limit.isascii() or not raw_limit.isdecimal() or len(raw_limit)>3 or history not in ("0","1"):
                    raise ValueError("Invalid retrieval filter")
                return jsonify(entries=search_reviewed(con,owner(),request.args.get("q",""),history=="1",
                                                       category=request.args.get("category"),limit=int(raw_limit)))
        except ValueError:
            return jsonify(error="Invalid query"),400

    @app.post("/api/research/reviewed/<kid>/revoke")
    @admin
    def research_revoke(kid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirm") is not True:
            return jsonify(error="Explicit revocation confirmation required"),400
        try:
            with closing(db()) as con:
                result=revoke_knowledge(con,owner(),kid,d.get("reason"))
            return jsonify(status="revoked") if result else (jsonify(error="Knowledge unavailable"),404)
        except PermissionError:
            return jsonify(error="Forbidden"),403
        except ValueError:
            return jsonify(error="Invalid revocation or inactive knowledge"),400

    @app.post("/api/research/drafts/purge")
    @admin
    def research_purge():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("confirm") is not True:
            return jsonify(error="Explicit confirmation required"),400
        try:
            with closing(db()) as con:
                return jsonify(deleted=purge_old_drafts(con,owner(),d.get("days")))
        except ValueError:
            return jsonify(error="Invalid retention period"),400

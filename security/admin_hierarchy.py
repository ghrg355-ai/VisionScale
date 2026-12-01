"""Singleton administrator authority; AI has no browser credentials."""
from contextlib import closing
from flask import jsonify, request, g
import json, os, time, secrets, hashlib
from security.approval_revocation import revoke_unexecuted
from security.private_scope import bind_legacy_main_admin
from security.authentication import write_session_active
from security.service_credentials import verify_service_credential
from security.capability_gateway import CAPABILITIES, delegated, active_capability, proposal_allowed, execution_allowed
from security import approval_binding, work_fence, research_manifest
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS main_admin_identity (id INTEGER PRIMARY KEY CHECK(id=1), account_id INTEGER UNIQUE NOT NULL REFERENCES auth_accounts(id))")
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_identity (id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)))")
    con.execute("INSERT OR IGNORE INTO ai_admin_identity(id) VALUES (1)")
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_permissions (capability TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)))")
    con.executemany("INSERT OR IGNORE INTO ai_admin_permissions(capability) VALUES (?)",[(c,) for c in CAPABILITIES])
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_approvals (id INTEGER PRIMARY KEY, capability TEXT NOT NULL REFERENCES ai_admin_permissions(capability), instruction TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')), requested_by INTEGER NOT NULL REFERENCES auth_accounts(id), reviewed_by INTEGER REFERENCES auth_accounts(id))")
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_audit (id INTEGER PRIMARY KEY, actor TEXT NOT NULL, event TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS ai_service_credentials (id INTEGER PRIMARY KEY CHECK(id=1), digest TEXT NOT NULL, expires INTEGER NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS ai_conversation_proposals (approval_id INTEGER PRIMARY KEY REFERENCES ai_admin_approvals(id), request_id TEXT UNIQUE NOT NULL REFERENCES communications(request_id))")
    con.execute("CREATE TABLE IF NOT EXISTS ai_admin_execution (approval_id INTEGER PRIMARY KEY REFERENCES ai_admin_approvals(id), result TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    approval_binding.schema(con)
    work_fence.schema(con)
    research_manifest.schema(con)
    bind_legacy_main_admin(con)
    con.execute("CREATE TRIGGER IF NOT EXISTS singleton_main_admin BEFORE INSERT ON auth_accounts WHEN NEW.role=\'admin\' AND EXISTS (SELECT 1 FROM auth_accounts WHERE role=\'admin\') BEGIN SELECT RAISE(ABORT,\'Main administrator already exists\'); END")
    con.execute("CREATE TRIGGER IF NOT EXISTS singleton_main_promote BEFORE UPDATE OF role ON auth_accounts WHEN NEW.role=\'admin\' AND OLD.role!=\'admin\' AND EXISTS (SELECT 1 FROM auth_accounts WHERE role=\'admin\') BEGIN SELECT RAISE(ABORT,\'Main administrator already exists\'); END")
    con.execute("UPDATE conversation_metadata SET owner_account_id=(SELECT account_id FROM main_admin_identity) WHERE owner_account_id IS NULL AND EXISTS (SELECT 1 FROM main_admin_identity)")
def audit(con,event,detail):
    con.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('main_admin',?,?)",(event,json.dumps(detail)))
def permitted(con,capability):
    return delegated(con,capability)
def service_authenticated(con):
    return verify_service_credential(con, request.headers.get('Authorization',''), int(time.time()), os.environ)

def auto_proposal(con,cid,account,rid,response):
    if not proposal_allowed(con,account,"diagnostics"): return
    if not con.execute("SELECT 1 FROM conversation_metadata m JOIN main_admin_identity a ON a.account_id=m.owner_account_id WHERE m.conversation_id=? AND a.account_id=? AND m.deleted_at IS NULL",(cid,account)).fetchone(): return
    try: p=json.loads(response)
    except (TypeError,ValueError): return
    if not isinstance(p,dict) or set(p)!={"capability","instruction"} or p["capability"]!="diagnostics" or not isinstance(p["instruction"],str) or not 1<=len(p["instruction"])<=2000: return
    cur=con.execute("INSERT INTO ai_admin_approvals(capability,instruction,requested_by) VALUES ('diagnostics',?,?)",(p["instruction"],account))
    con.execute("INSERT INTO ai_conversation_proposals VALUES (?,?)",(cur.lastrowid,rid))
    approval_binding.bind_proposal(con,cur.lastrowid)
    con.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('ai_admin','chat_proposal',?)",(json.dumps({"id":cur.lastrowid,"request_id":rid}),))

def record_denial(con,event,status):
    con.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('ai_admin',?,?)",(event,json.dumps({"status":status})))

def execute_approved(con,aid):
    row=con.execute("SELECT p.capability,p.requested_by FROM ai_admin_approvals p JOIN main_admin_identity m ON m.account_id=p.reviewed_by JOIN auth_accounts a ON a.id=m.account_id WHERE p.id=? AND p.status='approved' AND m.id=1 AND p.requested_by=m.account_id AND a.disabled=0 AND a.role='admin'",(aid,)).fetchone()
    if not row or not permitted(con,row[0]) or con.execute("SELECT 1 FROM ai_admin_execution WHERE approval_id=?",(aid,)).fetchone():
        record_denial(con,"execution_denied",409)
        return {"error":"Approval unavailable"},409
    if row[0]!="diagnostics":
        record_denial(con,"unsupported_execution",409)
        return {"error":"Capability executor unavailable"},409
    if not active_capability(con,row[1],row[0]):
        record_denial(con,"paused_execution",503)
        return {"error":"AI paused"},503
    if not execution_allowed(con,row[1],row[0],aid):
        record_denial(con,"approval_binding_denied",409)
        return {"error":"Approval binding unavailable; submit a fresh request"},409
    result={"database_ok":con.execute("PRAGMA quick_check").fetchone()[0]=="ok","enabled_departments":con.execute("SELECT COUNT(*) FROM departments WHERE enabled=1").fetchone()[0]}
    con.execute("INSERT INTO ai_admin_execution(approval_id,result) VALUES (?,?)",(aid,json.dumps(result)))
    con.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('ai_admin','executed',?)",(json.dumps({"id":aid,"capability":row[0]}),))
    return {"executed":True,"result":result},200

def dispatch_approved(db):
    # Trusted local worker, no HTTP credentials or arbitrary tool access.
    with closing(db()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if not permitted(con,"diagnostics") or not con.execute("SELECT 1 FROM ai_control WHERE id=1 AND paused=0").fetchone(): return False
        row=con.execute("SELECT p.id FROM ai_admin_approvals p JOIN main_admin_identity m ON m.account_id=p.reviewed_by JOIN auth_accounts a ON a.id=m.account_id WHERE p.status='approved' AND p.capability='diagnostics' AND m.id=1 AND p.requested_by=m.account_id AND a.disabled=0 AND a.role='admin' AND NOT EXISTS (SELECT 1 FROM ai_admin_execution e WHERE e.approval_id=p.id) AND EXISTS (SELECT 1 FROM ai_approval_bindings b JOIN ai_approval_decisions d ON d.approval_id=b.approval_id JOIN ai_permission_revision v ON v.id=1 AND v.revision=b.revision WHERE b.approval_id=p.id AND d.revision=b.revision AND d.digest=b.digest) ORDER BY p.id LIMIT 1").fetchone()
        if not row: return False
        if not approval_binding.approved_binding(con,row[0]):
            con.execute("UPDATE ai_admin_approvals SET status='rejected' WHERE id=? AND status='approved'",(row[0],))
            record_denial(con,"approval_binding_denied",409)
            return False
        _,status=execute_approved(con,row[0])
        return status==200

def install(app,db,admin):
    @app.post("/api/administration/service-token/rotate")
    @admin
    def hierarchy_rotate():
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not write_session_active(con): return jsonify(error="Authentication required"),401
            token=secrets.token_urlsafe(32)
            expiry=int(time.time())+86400
            con.execute("INSERT INTO ai_service_credentials VALUES (1,?,?) ON CONFLICT(id) DO UPDATE SET digest=excluded.digest,expires=excluded.expires",(hashlib.sha256(token.encode()).hexdigest(),expiry))
            audit(con,"token_rotated",{"expires":expiry})
        response=jsonify(token=token,expires=expiry)
        response.headers["Cache-Control"]="no-store"
        return response

    @app.post("/api/administration/service-token/revoke")
    @admin
    def hierarchy_revoke_token():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"confirm"} or d["confirm"] is not True:
            return jsonify(error="Explicit credential revocation confirmation required"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not write_session_active(con): return jsonify(error="Authentication required"),401
            # Keep an expired record even for an environment-only credential:
            # deletion would permit the legacy environment fallback again.
            con.execute("INSERT INTO ai_service_credentials VALUES (1,?,0) ON CONFLICT(id) DO UPDATE SET digest=excluded.digest,expires=0",("0"*64,))
            audit(con,"token_revoked",{})
        response=jsonify(status="revoked")
        response.headers["Cache-Control"]="no-store"
        return response

    @app.get("/api/administration/hierarchy")
    @admin
    def hierarchy_hierarchy():
        with closing(db()) as con:
            return jsonify(main_admin=g.identity[0],ai_admin={"identity":"central_private_ai","enabled":bool(con.execute("SELECT enabled FROM ai_admin_identity").fetchone()[0]),"permissions":dict(con.execute("SELECT capability,enabled FROM ai_admin_permissions"))})
    @app.patch("/api/administration/ai")
    @admin
    def hierarchy_configure():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"enabled","permissions"} or type(d["enabled"]) is not bool or not isinstance(d["permissions"],dict) or any(k not in CAPABILITIES or type(v) is not bool for k,v in d["permissions"].items()): return jsonify(error="Invalid configuration"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not write_session_active(con): return jsonify(error="Authentication required"),401
            con.execute("UPDATE ai_admin_identity SET enabled=?",(d["enabled"],))
            con.executemany("UPDATE ai_admin_permissions SET enabled=? WHERE capability=?",[(v,k) for k,v in d["permissions"].items()])
            revoked=revoke_unexecuted(con, None if not d["enabled"] else [k for k,v in d["permissions"].items() if not v])
            audit(con,"configuration",d)
            if revoked:
                audit(con,"unused_approvals_revoked",{"count":revoked})
        return jsonify(status="saved")
    @app.post("/api/administration/approvals")
    @admin
    def hierarchy_propose():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("capability") not in CAPABILITIES or not isinstance(d.get("instruction"),str) or not 1<=len(d["instruction"])<=2000: return jsonify(error="Invalid request"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not write_session_active(con): return jsonify(error="Authentication required"),401
            cur=con.execute("INSERT INTO ai_admin_approvals(capability,instruction,requested_by) VALUES (?,?,?)",(d["capability"],d["instruction"],g.identity[0]))
            approval_binding.bind_proposal(con,cur.lastrowid)
            audit(con,"approval_requested",{"id":cur.lastrowid})
            return jsonify(id=cur.lastrowid,status="pending"),201
    @app.patch("/api/administration/approvals/<int:aid>")
    @admin
    def hierarchy_review(aid):
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("status") not in ("approved","rejected"): return jsonify(error="Invalid decision"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not write_session_active(con): return jsonify(error="Authentication required"),401
            row=con.execute("SELECT capability FROM ai_admin_approvals WHERE id=? AND status='pending' AND requested_by=?",(aid,g.identity[0])).fetchone()
            if not row or (d["status"]=="approved" and not permitted(con,row[0])): return jsonify(error="Unavailable"),409
            if d["status"]=="approved" and not approval_binding.bind_decision(con,aid,g.identity[0]):
                return jsonify(error="Stale or unbound proposal; submit a fresh request"),409
            con.execute("UPDATE ai_admin_approvals SET status=?,reviewed_by=? WHERE id=?",(d["status"],g.identity[0],aid))
            audit(con,"approval_reviewed",{"id":aid,"status":d["status"]})
        return jsonify(status=d["status"],executed=False)
    @app.get("/api/administration/audit")
    @admin
    def hierarchy_logs():
        with closing(db()) as con:
            return jsonify(events=[dict(zip(("id","actor","event","detail","created_at"),r)) for r in con.execute("SELECT * FROM ai_admin_audit ORDER BY id DESC LIMIT 100")])

    @app.get("/api/administration/approvals")
    @admin
    def hierarchy_list_approvals():
        with closing(db()) as con:
            return jsonify(approvals=[dict(zip(("id","capability","instruction","status"),r)) for r in con.execute("SELECT id,capability,instruction,status FROM ai_admin_approvals ORDER BY id DESC LIMIT 100")])
    @app.post("/api/internal/ai/proposals")
    def hierarchy_service_proposal():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or d.get("capability") not in CAPABILITIES or not isinstance(d.get("instruction"),str) or not 1<=len(d["instruction"])<=2000:
            with closing(db()) as con, con: record_denial(con,"invalid_proposal",400)
            return jsonify(error="Invalid proposal"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not service_authenticated(con):
                record_denial(con,"authentication_denied",401)
                return jsonify(error="Authentication required"),401
            owner=con.execute("SELECT m.account_id FROM main_admin_identity m JOIN auth_accounts a ON a.id=m.account_id WHERE a.disabled=0 AND a.role='admin'").fetchone()
            if not owner or not proposal_allowed(con,owner[0],d["capability"]):
                record_denial(con,"proposal_denied",403)
                return jsonify(error="Capability unavailable"),403
            cur=con.execute("INSERT INTO ai_admin_approvals(capability,instruction,requested_by) VALUES (?,?,?)",(d["capability"],d["instruction"],owner[0]))
            approval_binding.bind_proposal(con,cur.lastrowid)
            con.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('ai_admin','proposal',?)",(json.dumps({"id":cur.lastrowid,"capability":d["capability"]}),))
            return jsonify(id=cur.lastrowid,status="pending",executed=False),201

    @app.post("/api/internal/ai/execute/<int:aid>")
    def hierarchy_execute(aid):
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not service_authenticated(con):
                record_denial(con,"authentication_denied",401)
                return jsonify(error="Authentication required"),401
            result,status=execute_approved(con,aid)
            return jsonify(result),status

    @app.get("/api/administration/conversation-proposals/<cid>")
    @admin
    def hierarchy_conversation_proposals(cid):
        with closing(db()) as con:
            rows=con.execute("SELECT p.id,p.capability,p.instruction,p.status,e.result FROM ai_conversation_proposals l JOIN ai_admin_approvals p ON p.id=l.approval_id JOIN conversation_messages cm ON cm.request_id=l.request_id JOIN conversation_metadata m ON m.conversation_id=cm.conversation_id LEFT JOIN ai_admin_execution e ON e.approval_id=p.id WHERE cm.conversation_id=? AND m.owner_account_id=? ORDER BY p.id DESC LIMIT 100",(cid,g.identity[0]))
            return jsonify(proposals=[dict(zip(("id","capability","instruction","status","result"),r)) for r in rows])
    @app.post("/api/administration/conversation-proposals/<cid>")
    @admin
    def hierarchy_chat_proposal(cid):
        d=request.get_json(silent=True)
        rid=d.get("request_id") if isinstance(d,dict) else None
        if not isinstance(rid,str): return jsonify(error="Invalid request"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            if not write_session_active(con): return jsonify(error="Authentication required"),401
            row=con.execute("SELECT c.response FROM communications c JOIN conversation_messages cm ON cm.request_id=c.request_id JOIN conversation_metadata m ON m.conversation_id=cm.conversation_id WHERE c.request_id=? AND cm.conversation_id=? AND m.owner_account_id=? AND m.deleted_at IS NULL AND c.status='ok'",(rid,cid,g.identity[0])).fetchone()
            if not row or not proposal_allowed(con,g.identity[0],"diagnostics"): return jsonify(error="Unavailable"),409
            # Model output is untrusted; accept only an exact structured diagnostic proposal.
            try: proposal=json.loads(row[0])
            except (ValueError,TypeError): return jsonify(error="No structured proposal"),400
            if not isinstance(proposal,dict) or set(proposal)!={"capability","instruction"} or proposal["capability"]!="diagnostics" or not isinstance(proposal["instruction"],str) or not 1<=len(proposal["instruction"])<=2000: return jsonify(error="Invalid proposal"),400
            if con.execute("SELECT 1 FROM ai_conversation_proposals WHERE request_id=?",(rid,)).fetchone(): return jsonify(error="Proposal already registered"),409
            cur=con.execute("INSERT INTO ai_admin_approvals(capability,instruction,requested_by) VALUES ('diagnostics',?,?)",(proposal["instruction"],g.identity[0]))
            con.execute("INSERT INTO ai_conversation_proposals VALUES (?,?)",(cur.lastrowid,rid))
            approval_binding.bind_proposal(con,cur.lastrowid)
            con.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('ai_admin','chat_proposal',?)",(json.dumps({"id":cur.lastrowid,"request_id":rid}),))
            return jsonify(id=cur.lastrowid,status="pending"),201

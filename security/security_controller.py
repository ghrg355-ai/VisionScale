"""Request boundary controls for the local VisionScale application."""
import os,time,secrets,hashlib
from contextlib import closing
from flask import request,g,jsonify
from security.route_policy import route_allowed
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS security_limits(bucket TEXT PRIMARY KEY, window INTEGER NOT NULL, hits INTEGER NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS security_events(id INTEGER PRIMARY KEY, event TEXT NOT NULL, path TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
def install(app,db,admin):
    @app.before_request
    def boundary():
        g.csp_nonce=secrets.token_urlsafe(24)
        if request.url_rule is not None:
            endpoint=request.url_rule.endpoint
            view=app.view_functions[endpoint]
            if not route_allowed(endpoint,request.url_rule.rule,request.method,getattr(view,'__vision_admin_protected__',False)):
                return jsonify(error='Route unavailable'),404
        if request.method not in ("GET","HEAD","OPTIONS"):
            if request.headers.get("Sec-Fetch-Site")=="cross-site" or request.headers.get("X-Vision-Request")!="1":
                return jsonify(error="Request rejected"),403
            if request.path=="/api/attachments" and request.method=="POST":
                request.max_content_length=6*1024*1024
                if request.mimetype!="multipart/form-data": return jsonify(error="Multipart required"),415
            elif not request.is_json: return jsonify(error="JSON required"),415
        if request.path.startswith("/api/"):
            now=int(time.time())//60
            sensitive=request.path in ("/api/auth/login","/api/auth/register","/api/auth/password")
            group="auth" if sensitive else "api"
            bucket=hashlib.sha256(((request.remote_addr or "unknown")+":"+group).encode()).hexdigest()
            with closing(db()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                con.execute("DELETE FROM security_limits WHERE window<?",(now-2,))
                con.execute("INSERT INTO security_limits VALUES (?,?,1) ON CONFLICT(bucket) DO UPDATE SET hits=CASE WHEN window=excluded.window THEN hits+1 ELSE 1 END,window=excluded.window",(bucket,now))
                hits=con.execute("SELECT hits FROM security_limits WHERE bucket=?",(bucket,)).fetchone()[0]
                if hits>(10 if sensitive else 180):
                    return jsonify(error="Rate limit exceeded"),429,{"Retry-After":str(60-int(time.time())%60)}
    @app.after_request
    def headers(response):
        nonce=getattr(g,"csp_nonce","")
        if response.mimetype=="text/html":
            # Only trusted template script/style tags are marked in source.
            response.headers["Content-Security-Policy"]="default-src 'none'; script-src 'nonce-"+nonce+"'; style-src 'self' 'nonce-"+nonce+"'; img-src 'self' data:; connect-src 'self'; manifest-src 'self'; worker-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["X-Frame-Options"]="DENY"
        response.headers["Referrer-Policy"]="no-referrer"
        local_media=(request.path=="/assistant" and response.status_code==200
                     and response.mimetype=="text/html" and getattr(g,"identity",None) is not None)
        media_scope="(self)" if local_media else "()"
        response.headers["Permissions-Policy"]=f"camera={media_scope}, microphone={media_scope}, geolocation=(), on-device-speech-recognition={media_scope}"
        response.headers["Cache-Control"]="no-store"
        if request.is_secure: response.headers["Strict-Transport-Security"]="max-age=31536000"
        if response.status_code in (401,403,413,415,429):
            try:
                with closing(db()) as con, con:
                    con.execute("INSERT INTO security_events(event,path) VALUES (?,?)",("http_"+str(response.status_code),request.url_rule.rule if request.url_rule else "unmatched"))
                    con.execute("DELETE FROM security_events WHERE id <= (SELECT COALESCE(MAX(id),0)-10000 FROM security_events)")
            except Exception: app.logger.warning("Security event persistence failed")
        if response.status_code>=400 and request.path.startswith(("/api/internal/ai/","/api/administration/","/api/attachments")):
            try:
                with closing(db()) as con, con:
                    import json
                    con.execute("INSERT INTO ai_admin_audit(actor,event,detail) VALUES ('request_boundary','request_denied',?)",(json.dumps({"status":response.status_code,"route":request.url_rule.rule if request.url_rule else "unmatched","method":request.method}),))
            except Exception: app.logger.warning("AI denial audit persistence failed")
        return response
    @app.get("/api/security/status")
    @admin
    def status():
        with closing(db()) as con:
            return jsonify(policy={"api_per_minute":180,"auth_per_minute":10,"max_request_bytes":app.config["MAX_CONTENT_LENGTH"],"secure_cookie":os.environ.get("VISION_LOCAL_HTTP")!="1","external_execution":False},events=[dict(id=x[0],event=x[1],path=x[2],created_at=x[3]) for x in con.execute("SELECT id,event,path,created_at FROM security_events ORDER BY id DESC LIMIT 100")])

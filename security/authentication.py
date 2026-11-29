"""Local authentication foundation. No email delivery or MFA enrollment."""
import hashlib, secrets, time, re, os
from werkzeug.security import generate_password_hash, check_password_hash
from flask import request, jsonify, redirect, g
from functools import wraps
from contextlib import closing
def digest(token): return hashlib.sha256(token.encode()).hexdigest()
def password_ok(p): return isinstance(p,str) and 12<=len(p)<=128
def username_ok(u): return isinstance(u,str) and re.fullmatch(r"[a-z0-9_]{3,40}",u) is not None
def schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS auth_accounts(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','user')), disabled INTEGER NOT NULL DEFAULT 0, failures INTEGER NOT NULL DEFAULT 0, locked_until INTEGER NOT NULL DEFAULT 0)")
    con.execute("CREATE TABLE IF NOT EXISTS auth_sessions(token_hash TEXT PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES auth_accounts(id), expires INTEGER NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS auth_events(id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES auth_accounts(id), event TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
def event(con,uid,name): con.execute("INSERT INTO auth_events(account_id,event) VALUES (?,?)",(uid,name))
def identity(con):
    token=request.cookies.get("vision_session","")
    if not token or len(token)>128: return None
    return con.execute("SELECT a.id,a.username,a.role FROM auth_sessions s JOIN auth_accounts a ON a.id=s.account_id WHERE s.token_hash=? AND s.expires>? AND a.disabled=0 AND (a.role!=\'admin\' OR EXISTS (SELECT 1 FROM main_admin_identity m WHERE m.account_id=a.id))",(digest(token),int(time.time()))).fetchone()
def install(app,db):
    def protected(role=None):
        def deco(f):
            @wraps(f)
            def wrapped(*args,**kwargs):
                with closing(db()) as con: user=identity(con)
                if not user: return redirect("/login") if request.path=="/" else (jsonify(error="Authentication required"),401)
                if role and user[2]!=role: return jsonify(error="Forbidden"),403
                if request.method not in ("GET","HEAD","OPTIONS") and request.headers.get("X-Vision-Request")!="1": return jsonify(error="Request header required"),403
                cid=kwargs.get("cid")
                if cid is None and request.path in ("/api/ai","/api/messaging/jobs","/api/assistant/interpret","/api/assistant/pins","/api/assistant/requests"):
                    payload=request.get_json(silent=True)
                    if isinstance(payload,dict): cid=payload.get("conversation_id")
                if isinstance(cid,str):
                    with closing(db()) as con:
                        if not con.execute("SELECT 1 FROM conversation_metadata WHERE conversation_id=? AND (owner_account_id IS NULL OR owner_account_id=?)",(cid,user[0])).fetchone(): return jsonify(error="Conversation unavailable"),404
                g.identity=user
                return f(*args,**kwargs)
            return wrapped
        return deco
    @app.get("/login")
    def login_page():
        return """<!doctype html><meta charset=utf-8><title>VisionScale login</title><h1>VisionScale Pro</h1><form id=f><label>Username <input id=u autocomplete=username required></label><label>Password <input id=p type=password autocomplete=current-password required></label><button>Login</button></form><p id=o role=status></p><script nonce="NONCE_PLACEHOLDER">f.onsubmit=async e=>{e.preventDefault();try{const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json','X-Vision-Request':'1'},body:JSON.stringify({username:u.value,password:p.value})});const d=await r.json();if(r.ok)location.href=d.role==='admin'?'/':'/api/auth/me';else o.textContent=d.error}catch(e){o.textContent='Login unavailable'}}</script>""".replace("NONCE_PLACEHOLDER",g.csp_nonce)
    @app.post("/api/auth/register")
    def register():
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Request header required"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or not username_ok(d.get("username")) or not password_ok(d.get("password")) or d["username"]=="admin": return jsonify(error="Invalid registration"),400
        if os.environ.get("VISION_ALLOW_REGISTRATION")!="1": return jsonify(error="Registration disabled"),403
        with closing(db()) as con, con:
            cur=con.execute("INSERT OR IGNORE INTO auth_accounts(username,password_hash,role) VALUES (?,?,'user')",(d["username"],generate_password_hash(d["password"])))
            if not cur.rowcount: return jsonify(error="Registration unavailable"),409
            event(con,cur.lastrowid,"registered")
        return jsonify(status="registered"),201
    @app.post("/api/auth/login")
    def login():
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Request header required"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or not username_ok(d.get("username")) or not isinstance(d.get("password"),str) or len(d["password"])>128: return jsonify(error="Invalid credentials"),401
        now=int(time.time())
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            row=con.execute("SELECT id,password_hash,role,disabled,failures,locked_until FROM auth_accounts WHERE username=?",(d["username"],)).fetchone()
            if row and row[2]=="admin" and not con.execute("SELECT 1 FROM main_admin_identity WHERE account_id=?",(row[0],)).fetchone(): return jsonify(error="Invalid credentials"),401
            if not row or row[3] or row[5]>now: return jsonify(error="Invalid credentials"),401
            if not check_password_hash(row[1],d["password"]):
                failures=row[4]+1 if row[5]==0 else 1
                con.execute("UPDATE auth_accounts SET failures=?,locked_until=? WHERE id=?",(failures,now+900 if failures>=5 else 0,row[0]))
                event(con,row[0],"login_failed")
                return jsonify(error="Invalid credentials"),401
            con.execute("UPDATE auth_accounts SET failures=0,locked_until=0 WHERE id=?",(row[0],))
            con.execute("DELETE FROM auth_sessions WHERE expires<=?",(now,))
            token=secrets.token_urlsafe(32)
            con.execute("INSERT INTO auth_sessions VALUES (?,?,?)",(digest(token),row[0],now+28800))
            event(con,row[0],"login")
        response=jsonify(role=row[2])
        response.set_cookie("vision_session",token,max_age=28800,httponly=True,samesite="Strict",secure=os.environ.get("VISION_LOCAL_HTTP")!="1")
        return response
    @app.get("/api/auth/me")
    @protected()
    def me(): return jsonify(id=g.identity[0],username=g.identity[1],role=g.identity[2])
    @app.post("/api/auth/logout")
    @protected()
    def logout():
        with closing(db()) as con, con:
            con.execute("DELETE FROM auth_sessions WHERE token_hash=?",(digest(request.cookies["vision_session"]),))
            event(con,g.identity[0],"logout")
        response=jsonify(status="logged_out"); response.delete_cookie("vision_session",secure=os.environ.get("VISION_LOCAL_HTTP")!="1",httponly=True,samesite="Strict"); return response
    @app.post("/api/auth/password")
    @protected()
    def change_password():
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or not password_ok(d.get("new_password")) or not isinstance(d.get("old_password"),str) or len(d["old_password"])>128: return jsonify(error="Invalid password"),400
        with closing(db()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            uid=g.identity[0]
            row=con.execute("SELECT password_hash FROM auth_accounts WHERE id=?",(uid,)).fetchone()
            if not check_password_hash(row[0],d["old_password"]): return jsonify(error="Invalid credentials"),403
            con.execute("UPDATE auth_accounts SET password_hash=? WHERE id=?",(generate_password_hash(d["new_password"]),uid))
            con.execute("DELETE FROM auth_sessions WHERE account_id=?",(uid,))
            event(con,uid,"password_changed")
        response=jsonify(status="password_changed"); response.delete_cookie("vision_session"); return response
    @app.get("/api/auth/accounts")
    @protected("admin")
    def accounts():
        with closing(db()) as con:
            return jsonify(accounts=[dict(id=x[0],username=x[1],role=x[2],disabled=bool(x[3])) for x in con.execute("SELECT id,username,role,disabled FROM auth_accounts ORDER BY id LIMIT 100")])
    @app.post("/api/auth/accounts/<int:uid>/revoke")
    @protected("admin")
    def revoke(uid):
        with closing(db()) as con, con:
            if not con.execute("SELECT 1 FROM auth_accounts WHERE id=?",(uid,)).fetchone(): return jsonify(error="Account unavailable"),404
            con.execute("DELETE FROM auth_sessions WHERE account_id=?",(uid,))
            event(con,uid,"sessions_revoked")
        return jsonify(status="revoked")
    @app.get("/api/auth/history")
    @protected("admin")
    def history():
        with closing(db()) as con:
            return jsonify(events=[dict(id=x[0],account_id=x[1],event=x[2],created_at=x[3]) for x in con.execute("SELECT id,account_id,event,created_at FROM auth_events ORDER BY id DESC LIMIT 100")])
    return protected("admin")

import os, secrets, sqlite3
from functools import wraps
from flask import Flask, request, jsonify, render_template
from private_ai import LEVELS, respond
app=Flask(__name__)
def admin(f):
    @wraps(f)
    def wrapped(*args,**kwargs):
        password=os.environ.get("VISION_ADMIN_PASSWORD","")
        auth=request.authorization
        if not password or not auth or auth.username!="admin" or not secrets.compare_digest(auth.password or "",password):
            return "Admin authentication required",401,{"WWW-Authenticate":'Basic realm="VisionScale"'}
        return f(*args,**kwargs)
    return wrapped
def db():
    con=sqlite3.connect(os.environ.get("VISION_DB","vision.db"))
    con.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, prompt TEXT, status TEXT)")
    return con
@app.get("/")
@admin
def dashboard():
    with db() as con:
        count=con.execute("SELECT COUNT(*) FROM history").fetchone()[0]
    return render_template("admin.html",levels=LEVELS,count=count,configured=bool(os.environ.get("VISION_MODEL")))
@app.post("/api/ai")
@admin
def chat():
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    prompt=data.get("prompt") if isinstance(data,dict) else None
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>8000:
        return jsonify(error="Invalid prompt"),400
    try:
        result=respond(prompt)
    except Exception:
        result={"status":"error","message":"Local model unavailable."}
    with db() as con:
        con.execute("INSERT INTO history(prompt,status) VALUES (?,?)",(prompt,result["status"]))
    return jsonify(result)
app.config["MAX_CONTENT_LENGTH"]=32768
if __name__=="__main__":
    app.run(host="127.0.0.1",port=5000,debug=False)

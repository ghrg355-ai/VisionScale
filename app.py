import os, secrets, sqlite3, shutil, time
from contextlib import closing
STARTED = time.monotonic()
from functools import wraps
from flask import Flask, request, jsonify, render_template, g, has_request_context
from private_ai.models.private_ai import LEVELS, respond, installed_models
from private_ai.core.central_intelligence import dispatch, classify
from private_ai.knowledge.knowledge_management import LEVELS as KNOWLEDGE_LEVELS, valid_source, retrieve_knowledge, knowledge_context
from private_ai.reasoning.reasoning_intelligence import infer
from private_ai.planning.planning_intelligence import build_plan
from private_ai.decision_making.decision_intelligence import evaluate
from private_ai.tools.tool_execution import TOOLS, execute as execute_tool
from private_ai.learning.learning_intelligence import assess as assess_learning, clean as learning_text, fingerprint
from private_ai.self_correction.correction_intelligence import assess as assess_correction
from private_ai.self_improvement.improvement_intelligence import assess as assess_improvement, observed as improvement_metrics
from multimedia.multimedia_intelligence import CAPABILITIES, validate as validate_media
from automation.workflows.workflow_intelligence import validate as validate_workflow, run as run_workflow
from private_ai.agents.multi_agent_intelligence import ROLES as AGENT_ROLES, coordinate
from automation.engines.automation_intelligence import validate as validate_automation, preview as preview_automation
import json
from private_ai.mathematics.mathematical_intelligence import calculate
from private_ai.research.research_intelligence import build_report
from private_ai.memory.long_term_memory import CATEGORIES, retrieve, inject
from private_ai.memory.short_term_memory import load_context, contextualize, MAX_EXCHANGES, MAX_CHARS
app=Flask(__name__, template_folder="apps", static_folder="apps/static", static_url_path="/static")
from database.migration_manager import migrate
from backend.controllers.generated_documents import schema as generated_schema, install as install_generated
from backend.controllers.attachments import schema as attachment_schema, install as install_attachments
from security.admin_hierarchy import schema as hierarchy_schema, install as install_hierarchy, auto_proposal, permitted
from backend.controllers.specialized_assistants import schema as specialized_schema, install as install_specialized
from backend.controllers.database_controller import install as install_database
from backend.controllers.conversation_library import install as install_library
from backend.controllers.conversation_controller import install as install_conversations
from backend.repositories.message_repository import schema as messaging_schema
from backend.controllers.messaging_controller import install as install_messaging
from backend.controllers.assistant_workspace import schema as assistant_schema, install as install_assistant
from security.security_controller import schema as security_schema, install as install_security
from security.authentication import schema as auth_schema, install as install_auth, password_ok
from werkzeug.security import generate_password_hash
def db():
    con=sqlite3.connect(os.environ.get("VISION_DB","vision.db"))
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, prompt TEXT, status TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS departments (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)))")
    con.executemany("INSERT OR IGNORE INTO departments(name) VALUES (?)", [(name,) for name in ["Central Intelligence","Communication","Memory","Knowledge","Research","Reasoning","Planning","Decision Making","Mathematics","Machine Learning","Deep Learning","Automation","Agents","Image","Video","Voice","Music","Face Editing","Animation","Education","Graphics","3D","Programming","Evaluation","Learning","Self Improvement"]])
    con.execute("CREATE TABLE IF NOT EXISTS ai_control (id INTEGER PRIMARY KEY CHECK(id=1), paused INTEGER NOT NULL DEFAULT 0 CHECK(paused IN (0,1)))")
    con.execute("INSERT OR IGNORE INTO ai_control(id) VALUES (1)")
    con.execute("CREATE TABLE IF NOT EXISTS model_config (id INTEGER PRIMARY KEY CHECK(id=1), name TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS communications (id INTEGER PRIMARY KEY, request_id TEXT UNIQUE NOT NULL, prompt TEXT NOT NULL, response TEXT NOT NULL, department TEXT NOT NULL, model TEXT NOT NULL, status TEXT NOT NULL, duration_ms INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, archived INTEGER NOT NULL DEFAULT 0)")
    con.execute("CREATE TABLE IF NOT EXISTS conversation_messages (conversation_id TEXT NOT NULL REFERENCES conversations(id), request_id TEXT UNIQUE NOT NULL REFERENCES communications(request_id))")
    con.execute("CREATE INDEX IF NOT EXISTS conversation_lookup ON conversation_messages(conversation_id)")
    con.execute("CREATE TABLE IF NOT EXISTS memory_config (id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)))")
    con.execute("INSERT OR IGNORE INTO memory_config(id) VALUES (1)")
    con.execute("CREATE TABLE IF NOT EXISTS long_memory (id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id), category TEXT NOT NULL, content TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 1 CHECK(priority BETWEEN 1 AND 5), approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE INDEX IF NOT EXISTS long_memory_scope ON long_memory(conversation_id,approved)")
    con.execute("CREATE TABLE IF NOT EXISTS knowledge_sources (id INTEGER PRIMARY KEY, title TEXT NOT NULL, url TEXT UNIQUE NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS knowledge (id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES knowledge_sources(id), title TEXT NOT NULL, category TEXT NOT NULL, level TEXT NOT NULL, content TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0, reviewed_at TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS research_tasks (id INTEGER PRIMARY KEY, question TEXT NOT NULL, category TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS research_evidence (id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES research_tasks(id), source_id INTEGER NOT NULL REFERENCES knowledge_sources(id), excerpt TEXT NOT NULL, reliability INTEGER NOT NULL CHECK(reliability BETWEEN 1 AND 5), assessment TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)))")
    con.execute("CREATE INDEX IF NOT EXISTS research_evidence_task ON research_evidence(task_id,approved)")
    con.execute("CREATE TABLE IF NOT EXISTS calculations (id INTEGER PRIMARY KEY, expression TEXT NOT NULL, operation TEXT NOT NULL, result TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS reasoning_history (id INTEGER PRIMARY KEY, input TEXT NOT NULL, result TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS plans (id INTEGER PRIMARY KEY, goal TEXT NOT NULL, input TEXT NOT NULL, result TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY, goal TEXT NOT NULL, input TEXT NOT NULL, result TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS automation_tasks (id INTEGER PRIMARY KEY, spec TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS automation_events (id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES automation_tasks(id), event TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS agents (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, role TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)))")
    con.execute("CREATE TABLE IF NOT EXISTS agent_runs (id INTEGER PRIMARY KEY, input TEXT NOT NULL, result TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS agent_events (id INTEGER PRIMARY KEY, event TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("INSERT OR IGNORE INTO departments(name) VALUES ('Tools')")
    con.execute("CREATE TABLE IF NOT EXISTS tool_registry (name TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)))")
    con.executemany("INSERT OR IGNORE INTO tool_registry(name) VALUES (?)",[(name,) for name in TOOLS])
    con.execute("CREATE TABLE IF NOT EXISTS tool_runs (id INTEGER PRIMARY KEY, name TEXT NOT NULL REFERENCES tool_registry(name), status TEXT NOT NULL, detail TEXT NOT NULL, duration_ms INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("INSERT OR IGNORE INTO departments(name) VALUES ('Workflow')")
    con.execute("CREATE TABLE IF NOT EXISTS workflows (id INTEGER PRIMARY KEY, spec TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS workflow_events (id INTEGER PRIMARY KEY, workflow_id INTEGER NOT NULL REFERENCES workflows(id), event TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS learning_proposals (id INTEGER PRIMARY KEY, spec TEXT NOT NULL, digest TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, parent_id INTEGER REFERENCES learning_proposals(id), status TEXT NOT NULL DEFAULT 'pending', knowledge_id INTEGER REFERENCES knowledge(id) ON DELETE SET NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS learning_events (id INTEGER PRIMARY KEY, proposal_id INTEGER NOT NULL REFERENCES learning_proposals(id), event TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("INSERT OR IGNORE INTO departments(name) VALUES ('Self Correction')")
    con.execute("CREATE TABLE IF NOT EXISTS corrections (id INTEGER PRIMARY KEY, spec TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', version INTEGER NOT NULL DEFAULT 1, parent_id INTEGER REFERENCES corrections(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS correction_events (id INTEGER PRIMARY KEY, correction_id INTEGER NOT NULL REFERENCES corrections(id), event TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS improvements (id INTEGER PRIMARY KEY, spec TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', version INTEGER NOT NULL DEFAULT 1, parent_id INTEGER REFERENCES improvements(id), previous_id INTEGER REFERENCES improvements(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS improvement_profile (id INTEGER PRIMARY KEY CHECK(id=1), active_id INTEGER REFERENCES improvements(id))")
    con.execute("INSERT OR IGNORE INTO improvement_profile(id) VALUES (1)")
    con.execute("CREATE TABLE IF NOT EXISTS improvement_events (id INTEGER PRIMARY KEY, improvement_id INTEGER NOT NULL REFERENCES improvements(id), event TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("INSERT OR IGNORE INTO departments(name) VALUES ('Multimedia')")
    con.execute("CREATE TABLE IF NOT EXISTS media_engines (id INTEGER PRIMARY KEY, name TEXT NOT NULL, model TEXT NOT NULL, capability TEXT NOT NULL, UNIQUE(name,model,capability))")
    con.execute("CREATE TABLE IF NOT EXISTS media_jobs (id INTEGER PRIMARY KEY, spec TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS media_events (id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL REFERENCES media_jobs(id), event TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    auth_schema(con)
    security_schema(con)
    assistant_schema(con)
    messaging_schema(con)
    specialized_schema(con)
    con.commit()
    try:
        migrate(con)
        hierarchy_schema(con)
        attachment_schema(con)
        generated_schema(con)
        from private_ai.personalities.workspace import schema as personality_schema
        personality_schema(con)
        from private_ai.personalities.common_chat import schema as common_chat_schema
        common_chat_schema(con)
        from private_ai.personalities.collaboration import schema as collaboration_schema
        collaboration_schema(con)
        from private_ai.personalities.model_routing import schema as model_route_schema
        model_route_schema(con)
        from private_ai.memory.context_fence import schema as context_fence_schema
        context_fence_schema(con)
        from private_ai.memory.shared_retention import schema as shared_retention_schema
        shared_retention_schema(con)
        con.commit()
    except Exception:
        con.close()
        raise
    return con

from private_ai.personalities.model_routing import selected_model, resolve_route, bound_model
admin=install_auth(app,db)
install_security(app,db,admin)
install_assistant(app,db,admin)
install_conversations(app,db,admin)
install_library(app,db,admin)
install_database(app,db,admin)
from backend.controllers.research_knowledge_controller import install as install_research_knowledge
install_research_knowledge(app,db,admin)
from backend.controllers.research_command_controller import install as install_research_commands
install_research_commands(app,db,admin)
from backend.controllers.research_scheduler_controller import install as install_research_scheduler
install_research_scheduler(app,db,admin)
from backend.controllers.skill_proposal_controller import install as install_skill_proposals

def generate_skill_design(prompt):
    with closing(db()) as con:
        model=selected_model(con)
    result=respond(prompt,model)
    if result.get("status")!="ok":
        raise RuntimeError("Local model unavailable")
    return result["message"]

install_skill_proposals(app,db,admin,generate_skill_design)
from backend.controllers.skill_test_controller import install as install_skill_tests
install_skill_tests(app,db,admin,generate_skill_design)
from backend.controllers.skill_review_controller import install as install_skill_reviews
install_skill_reviews(app,db,admin)
from backend.controllers.skill_installation_controller import install as install_skill_registry
install_skill_registry(app,db,admin)
from backend.controllers.skill_version_controller import install as install_skill_versions
install_skill_versions(app,db,admin)
from backend.controllers.skill_recovery_controller import install as install_skill_recovery
install_skill_recovery(app,db,admin)

@app.cli.command("research-schedule-tick")
def research_schedule_tick():
    if os.environ.get("VISION_RESEARCH_NETWORK")!="1":
        raise RuntimeError("Research scheduling disabled")
    from private_ai.research.scheduler import tick
    from contextlib import closing
    with closing(db()) as con:
        tick(con)


@app.cli.command("research-worker-once")
def research_worker_once():
    if os.environ.get("VISION_RESEARCH_NETWORK")!="1":
        raise RuntimeError("Research network worker disabled")
    from private_ai.research.brave_search import BraveSearchProvider
    from private_ai.research.web_fetch import fetch_page
    from private_ai.research.job_queue import run_one
    from contextlib import closing
    provider=BraveSearchProvider(os.environ.get("BRAVE_SEARCH_API_KEY",""))
    with closing(db()) as con:
        run_one(con,provider=provider,fetcher=fetch_page,allow_network=True)

@app.cli.command("research-cycle")
def research_cycle():
    if os.environ.get("VISION_RESEARCH_NETWORK")!="1":
        raise RuntimeError("Research network supervision disabled")
    from private_ai.research.brave_search import BraveSearchProvider
    from private_ai.research.web_fetch import fetch_page
    from private_ai.research.supervisor import cycle
    provider=BraveSearchProvider(os.environ.get("BRAVE_SEARCH_API_KEY",""))
    with closing(db()) as con:
        result=cycle(con,provider=provider,fetcher=fetch_page,allow_network=True)
    print("Research cycle: expired=%d scheduled=%d processed=%d" % (result["expired"],len(result["scheduled"]),len(result["processed"])))

install_hierarchy(app,db,admin)
from backend.controllers.personalities import install as install_personalities
install_personalities(app,db,admin,selected_model)
from backend.controllers.personality_workspace import install as install_personality_workspace
install_personality_workspace(app,db,admin,selected_model)
install_attachments(app,db,admin)
install_generated(app,db,admin)
install_specialized(app,db,admin)
# Preview retrieval is opt-in until worker and public-session integration are ready.
if os.environ.get("VISION_MEDIA_PREVIEWS") == "1":
    from backend.controllers.media_preview import create_preview_blueprint
    from backend.services.media_preview_storage import PreviewStorage
    from security.authentication import identity as preview_identity
    def resolve_preview_owner():
        with closing(db()) as con:
            account = preview_identity(con)
        return f"user:{account[0]}" if account and account[2]=="admin" else None
    preview_storage = PreviewStorage(os.environ.get("VISION_PREVIEW_DB", os.environ.get("VISION_DB", "vision.db")))
    app.register_blueprint(create_preview_blueprint(preview_storage, resolve_preview_owner))
@app.cli.command("bootstrap-admin")
def bootstrap_admin():
    import getpass
    password=getpass.getpass("New administrator password: ")
    if not password_ok(password): raise ValueError("Password must be 12–128 characters")
    from security.admin_bootstrap import bootstrap_main_admin
    with closing(db()) as con:
        bootstrap_main_admin(con, generate_password_hash(password))
    print("Administrator created")

@app.get("/")
@admin
def dashboard():
    with closing(db()) as con:
        model=selected_model(con)
        stats=dict(con.execute("SELECT status, COUNT(*) FROM history GROUP BY status"))
        paused=bool(con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0])
        departments=con.execute("SELECT id,name,enabled FROM departments ORDER BY id").fetchall()
        recent=con.execute("SELECT id,status FROM history ORDER BY id DESC LIMIT 10").fetchall()
        from private_ai.research.overview import research_overview
        try:
            research=research_overview(con,str(g.identity[0]))
        except PermissionError:
            return jsonify(error="Forbidden"),403
    disk=shutil.disk_usage(os.path.dirname(os.path.abspath(os.environ.get("VISION_DB","vision.db"))))
    return render_template("admin_panel/templates/admin.html",levels=LEVELS,count=sum(stats.values()),configured=bool(model),model=model,stats=stats,recent=recent,departments=departments,paused=paused,research=research,disk_free=round(disk.free/1024**3,1),uptime=int(time.monotonic()-STARTED))
@app.get("/api/departments")
@admin
def list_departments():
    with closing(db()) as con:
        return jsonify([dict(id=i,name=n,enabled=bool(e)) for i,n,e in con.execute("SELECT id,name,enabled FROM departments ORDER BY id")])

@app.post("/api/departments")
@admin
def create_department():
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    name=data.get("name") if isinstance(data,dict) else None
    if not isinstance(name,str) or not 1<=len(name.strip())<=80:
        return jsonify(error="Invalid department name"),400
    try:
        with closing(db()) as con, con:
            cur=con.execute("INSERT INTO departments(name) VALUES (?)",(name.strip(),))
            return jsonify(id=cur.lastrowid,name=name.strip(),enabled=False),201
    except sqlite3.IntegrityError:
        return jsonify(error="Department already exists"),409

@app.patch("/api/departments/<int:department_id>")
@admin
def update_department(department_id):
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    if not isinstance(data,dict) or type(data.get("enabled")) is not bool:
        return jsonify(error="Boolean enabled required"),400
    with closing(db()) as con, con:
        cur=con.execute("UPDATE departments SET enabled=? WHERE id=?",(int(data["enabled"]),department_id))
        if not cur.rowcount:
            return jsonify(error="Department not found"),404
    return jsonify(id=department_id,enabled=data["enabled"])

@app.get("/api/ai/control")
@admin
def ai_control():
    with closing(db()) as con:
        paused=bool(con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0])
        model=selected_model(con)
    return jsonify(paused=paused,mode="advisory",autonomous_execution=False,model_configured=bool(model))

@app.patch("/api/ai/control")
@admin
def change_ai_control():
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    if not isinstance(data,dict) or type(data.get("paused")) is not bool:
        return jsonify(error="Boolean paused required"),400
    with closing(db()) as con, con:
        con.execute("UPDATE ai_control SET paused=? WHERE id=1",(int(data["paused"]),))
    return jsonify(paused=data["paused"])

@app.get("/api/models")
@admin
def models():
    with closing(db()) as con:
        selected=selected_model(con)
    try:
        available=installed_models()
    except Exception:
        return jsonify(selected=selected,available=[],reachable=False)
    return jsonify(selected=selected,available=available,reachable=True)

@app.patch("/api/models")
@admin
def select_model():
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    name=data.get("name") if isinstance(data,dict) else None
    if not isinstance(name,str) or not 1<=len(name)<=200:
        return jsonify(error="Invalid model name"),400
    try:
        available=installed_models()
    except Exception:
        return jsonify(error="Local Ollama unavailable"),503
    if name not in available:
        return jsonify(error="Model not installed"),400
    with closing(db()) as con, con:
        con.execute("INSERT INTO model_config(id,name) VALUES (1,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name",(name,))
    return jsonify(selected=name)

@app.get("/api/ai/messages")
@admin
def messages():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        rows=con.execute("SELECT request_id,prompt,response,department,model,status,duration_ms,created_at FROM communications c WHERE NOT EXISTS (SELECT 1 FROM conversation_messages cm JOIN conversation_metadata m ON m.conversation_id=cm.conversation_id WHERE cm.request_id=c.request_id AND m.owner_account_id IS NOT NULL AND m.owner_account_id!=?) ORDER BY id DESC LIMIT 20",(g.identity[0],)).fetchall()
        return jsonify(messages=[dict(row) for row in rows])

@app.get("/api/conversations")
@admin
def conversations():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(conversations=[dict(r) for r in con.execute("SELECT id,title,created_at,archived FROM conversations WHERE NOT EXISTS (SELECT 1 FROM conversation_metadata m WHERE m.conversation_id=conversations.id AND m.deleted_at IS NOT NULL) AND EXISTS (SELECT 1 FROM conversation_metadata m WHERE m.conversation_id=conversations.id AND (m.owner_account_id IS NULL OR m.owner_account_id=?)) ORDER BY created_at DESC,id DESC LIMIT 200",(g.identity[0],))])

@app.post("/api/conversations")
@admin
def new_conversation():
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    title=data.get("title") if isinstance(data,dict) else None
    if not isinstance(title,str) or not 1<=len(title.strip())<=120:
        return jsonify(error="Invalid title"),400
    cid=secrets.token_hex(16)
    with closing(db()) as con, con:
        con.execute("INSERT INTO conversations(id,title) VALUES (?,?)",(cid,title.strip()))
        con.execute("UPDATE conversation_metadata SET owner_account_id=? WHERE conversation_id=?",(g.identity[0],cid))
    return jsonify(id=cid,title=title.strip()),201

@app.patch("/api/conversations/<cid>")
@admin
def edit_conversation(cid):
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    if not isinstance(data,dict) or not data or set(data)-{"title","archived"}:
        return jsonify(error="Invalid update"),400
    title=data.get("title")
    archived=data.get("archived")
    if ("title" in data and (not isinstance(title,str) or not 1<=len(title.strip())<=120)) or ("archived" in data and type(archived) is not bool):
        return jsonify(error="Invalid update"),400
    with closing(db()) as con, con:
        cur=con.execute("UPDATE conversations SET title=COALESCE(?,title),archived=COALESCE(?,archived) WHERE id=? AND NOT EXISTS (SELECT 1 FROM conversation_metadata m WHERE m.conversation_id=conversations.id AND m.deleted_at IS NOT NULL)",(title.strip() if title is not None else None,archived,cid))
        if not cur.rowcount:
            return jsonify(error="Conversation not found"),404
    return jsonify(id=cid)

@app.get("/api/conversations/<cid>/messages")
@admin
def conversation_history(cid):
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        if not con.execute("SELECT 1 FROM conversations WHERE id=?",(cid,)).fetchone():
            return jsonify(error="Conversation not found"),404
        rows=con.execute("SELECT c.request_id,c.prompt,c.response,c.status,c.department,c.created_at,c.personality,c.peer_sender FROM communications c JOIN conversation_messages m ON m.request_id=c.request_id WHERE m.conversation_id=? ORDER BY c.id DESC LIMIT 100",(cid,)).fetchall()
        from private_ai.personalities.collaboration import enabled as collaboration_enabled
        return jsonify(messages=[dict(r) for r in reversed(rows)],collaboration_enabled=collaboration_enabled(con,cid))

@app.get("/api/ai/memory")
@admin
def memory_status():
    with closing(db()) as con:
        enabled=bool(con.execute("SELECT enabled FROM memory_config WHERE id=1").fetchone()[0])
    return jsonify(enabled=enabled,max_exchanges=MAX_EXCHANGES,max_chars=MAX_CHARS)

@app.patch("/api/ai/memory")
@admin
def memory_update():
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    if not isinstance(data,dict) or type(data.get("enabled")) is not bool:
        return jsonify(error="Boolean enabled required"),400
    with closing(db()) as con, con:
        con.execute("UPDATE memory_config SET enabled=? WHERE id=1",(int(data["enabled"]),))
    return jsonify(enabled=data["enabled"])

@app.get("/api/conversations/<cid>/memory")
@admin
def list_long_memory(cid):
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        if not con.execute("SELECT 1 FROM conversations WHERE id=?",(cid,)).fetchone():
            return jsonify(error="Conversation not found"),404
        return jsonify(memories=[dict(r) for r in con.execute("SELECT * FROM long_memory WHERE conversation_id=? ORDER BY id DESC LIMIT 200",(cid,))])

@app.post("/api/conversations/<cid>/memory")
@admin
def create_long_memory(cid):
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict):
        return jsonify(error="Invalid memory"),400
    category,content,priority=d.get("category"),d.get("content"),d.get("priority",1)
    if category not in CATEGORIES or not isinstance(content,str) or not 1<=len(content.strip())<=1000 or type(priority) is not int or not 1<=priority<=5:
        return jsonify(error="Invalid memory"),400
    with closing(db()) as con, con:
        if not con.execute("SELECT 1 FROM conversations WHERE id=? AND archived=0",(cid,)).fetchone():
            return jsonify(error="Conversation unavailable"),404
        cur=con.execute("INSERT INTO long_memory(conversation_id,category,content,priority) VALUES (?,?,?,?)",(cid,category,content.strip(),priority))
        return jsonify(id=cur.lastrowid,approved=False),201

@app.route("/api/conversations/<cid>/memory/<int:mid>",methods=["PATCH","DELETE"])
@admin
def manage_long_memory(cid,mid):
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    with closing(db()) as con, con:
        if request.method=="DELETE":
            cur=con.execute("DELETE FROM long_memory WHERE id=? AND conversation_id=?",(mid,cid))
        else:
            d=request.get_json(silent=True)
            if not isinstance(d,dict) or type(d.get("approved")) is not bool:
                return jsonify(error="Boolean approved required"),400
            cur=con.execute("UPDATE long_memory SET approved=? WHERE id=? AND conversation_id=?",(int(d["approved"]),mid,cid))
        if not cur.rowcount:
            return jsonify(error="Memory not found"),404
    return jsonify(id=mid)

@app.route("/api/knowledge/sources",methods=["GET","POST"])
@admin
def knowledge_sources():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(sources=[dict(r) for r in con.execute("SELECT * FROM knowledge_sources ORDER BY id DESC LIMIT 300")])
        if request.headers.get("X-Vision-Request")!="1":
            return jsonify(error="Required request header missing"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid source"),400
        title,url=d.get("title"),d.get("url")
        if not isinstance(title,str) or not 1<=len(title.strip())<=200 or not isinstance(url,str) or len(url)>1000 or not valid_source(url):
            return jsonify(error="Invalid source"),400
        try:
            cur=con.execute("INSERT INTO knowledge_sources(title,url) VALUES (?,?)",(title.strip(),url))
        except sqlite3.IntegrityError:
            return jsonify(error="Source already registered"),409
        return jsonify(id=cur.lastrowid),201

@app.route("/api/knowledge",methods=["GET","POST"])
@admin
def knowledge_entries():
    with closing(db()) as con, con:
        if request.method=="GET":
            q=request.args.get("q","")[:200]
            con.row_factory=sqlite3.Row
            rows=con.execute("SELECT k.*,s.url AS source_url FROM knowledge k JOIN knowledge_sources s ON s.id=k.source_id WHERE instr(lower(k.title||' '||k.category||' '||k.content),lower(?))>0 ORDER BY k.id DESC LIMIT 200",(q,))
            return jsonify(entries=[dict(r) for r in rows])
        if request.headers.get("X-Vision-Request")!="1":
            return jsonify(error="Required request header missing"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid entry"),400
        title,category,content,level,sid=(d.get(k) for k in ("title","category","content","level","source_id"))
        if any(not isinstance(v,str) or not 1<=len(v.strip())<=n for v,n in ((title,200),(category,100),(content,2000))) or level not in KNOWLEDGE_LEVELS or type(sid) is not int:
            return jsonify(error="Invalid entry"),400
        if not con.execute("SELECT 1 FROM knowledge_sources WHERE id=?",(sid,)).fetchone():
            return jsonify(error="Source not found"),404
        cur=con.execute("INSERT INTO knowledge(source_id,title,category,level,content) VALUES (?,?,?,?,?)",(sid,title.strip(),category.strip(),level,content.strip()))
        return jsonify(id=cur.lastrowid,approved=False),201

@app.route("/api/knowledge/<int:kid>",methods=["PATCH","DELETE"])
@admin
def knowledge_review(kid):
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    with closing(db()) as con, con:
        if request.method=="DELETE":
            cur=con.execute("DELETE FROM knowledge WHERE id=?",(kid,))
        else:
            d=request.get_json(silent=True)
            if not isinstance(d,dict) or type(d.get("approved")) is not bool:
                return jsonify(error="Boolean approved required"),400
            cur=con.execute("UPDATE knowledge SET approved=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=?",(int(d["approved"]),kid))
        if not cur.rowcount:
            return jsonify(error="Entry not found"),404
    return jsonify(id=kid)

@app.route("/api/research",methods=["GET","POST"])
@admin
def research_tasks():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(tasks=[dict(r) for r in con.execute("SELECT * FROM research_tasks ORDER BY id DESC LIMIT 200")])
        if request.headers.get("X-Vision-Request")!="1":
            return jsonify(error="Required request header missing"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid task"),400
        q,c=d.get("question"),d.get("category")
        if any(not isinstance(v,str) or not 1<=len(v.strip())<=n for v,n in ((q,1000),(c,100))):
            return jsonify(error="Invalid task"),400
        cur=con.execute("INSERT INTO research_tasks(question,category) VALUES (?,?)",(q.strip(),c.strip()))
        return jsonify(id=cur.lastrowid),201

@app.route("/api/research/<int:tid>/evidence",methods=["GET","POST"])
@admin
def research_evidence(tid):
    with closing(db()) as con, con:
        if not con.execute("SELECT 1 FROM research_tasks WHERE id=?",(tid,)).fetchone():
            return jsonify(error="Task not found"),404
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(evidence=[dict(r) for r in con.execute("SELECT e.*,s.title AS source_title,s.url FROM research_evidence e JOIN knowledge_sources s ON s.id=e.source_id WHERE e.task_id=? ORDER BY e.id DESC LIMIT 200",(tid,))])
        if request.headers.get("X-Vision-Request")!="1":
            return jsonify(error="Required request header missing"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid evidence"),400
        sid,x,r,a=(d.get(k) for k in ("source_id","excerpt","reliability","assessment"))
        if type(sid) is not int or type(r) is not int or not 1<=r<=5 or any(not isinstance(v,str) or not 1<=len(v.strip())<=n for v,n in ((x,2000),(a,1000))):
            return jsonify(error="Invalid evidence"),400
        if not con.execute("SELECT 1 FROM knowledge_sources WHERE id=?",(sid,)).fetchone():
            return jsonify(error="Source not found"),404
        cur=con.execute("INSERT INTO research_evidence(task_id,source_id,excerpt,reliability,assessment) VALUES (?,?,?,?,?)",(tid,sid,x.strip(),r,a.strip()))
        return jsonify(id=cur.lastrowid,approved=False),201

@app.patch("/api/research/<int:tid>/evidence/<int:eid>")
@admin
def review_evidence(tid,eid):
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or type(d.get("approved")) is not bool:
        return jsonify(error="Boolean approved required"),400
    with closing(db()) as con, con:
        cur=con.execute("UPDATE research_evidence SET approved=? WHERE task_id=? AND id=?",(int(d["approved"]),tid,eid))
        if not cur.rowcount:
            return jsonify(error="Evidence not found"),404
    return jsonify(id=eid)

@app.get("/api/research/<int:tid>/report")
@admin
def research_report(tid):
    with closing(db()) as con:
        task=con.execute("SELECT question FROM research_tasks WHERE id=?",(tid,)).fetchone()
        if not task:
            return jsonify(error="Task not found"),404
        rows=con.execute("SELECT e.id,s.title,s.url,e.excerpt,e.reliability,e.assessment FROM research_evidence e JOIN knowledge_sources s ON s.id=e.source_id WHERE e.task_id=? AND e.approved=1 ORDER BY e.reliability DESC,e.id LIMIT 50",(tid,)).fetchall()
    return jsonify(build_report(task[0],rows))

@app.route("/api/math",methods=["GET","POST"])
@admin
def math_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(calculations=[dict(row) for row in con.execute("SELECT * FROM calculations ORDER BY id DESC LIMIT 100")])
        if request.headers.get("X-Vision-Request")!="1":
            return jsonify(error="Required request header missing"),403
        if not con.execute("SELECT enabled FROM departments WHERE name='Mathematics'").fetchone()[0]:
            return jsonify(error="Enable Mathematics department first"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid calculation"),400
        expression,operation=d.get("expression"),d.get("operation")
        try:
            result=calculate(expression,operation)
        except (ValueError,ArithmeticError,RecursionError) as exc:
            return jsonify(error=str(exc)),400
        cur=con.execute("INSERT INTO calculations(expression,operation,result) VALUES (?,?,?)",(expression,operation,result))
        return jsonify(id=cur.lastrowid,result=result),201

@app.route("/api/reasoning",methods=["GET","POST"])
@admin
def reasoning_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(history=[dict(row) for row in con.execute("SELECT * FROM reasoning_history ORDER BY id DESC LIMIT 50")])
        if request.headers.get("X-Vision-Request")!="1":
            return jsonify(error="Required request header missing"),403
        enabled={row[0] for row in con.execute("SELECT name FROM departments WHERE enabled=1")}
        if "Reasoning" not in enabled:
            return jsonify(error="Enable Reasoning department first"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid input"),400
        if d.get("math_checks") and "Mathematics" not in enabled:
            return jsonify(error="Enable Mathematics department first"),403
        query=d.get("knowledge_query","")
        if not isinstance(query,str) or len(query)>200:
            return jsonify(error="Invalid knowledge query"),400
        try:
            result=infer(d)
        except (ValueError,ArithmeticError,RecursionError) as exc:
            return jsonify(error=str(exc)),400
        result["knowledge_references"]=retrieve_knowledge(con,query) if query and "Knowledge" in enabled else []
        cur=con.execute("INSERT INTO reasoning_history(input,result) VALUES (?,?)",(json.dumps(d),json.dumps(result)))
        return jsonify(id=cur.lastrowid,**result),201

@app.route("/api/plans",methods=["GET","POST"])
@admin
def plans_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(plans=[dict(row) for row in con.execute("SELECT * FROM plans ORDER BY id DESC LIMIT 50")])
        if request.headers.get("X-Vision-Request")!="1":
            return jsonify(error="Required request header missing"),403
        enabled={row[0] for row in con.execute("SELECT name FROM departments WHERE enabled=1")}
        if "Planning" not in enabled:
            return jsonify(error="Enable Planning department first"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid plan"),400
        reasoning=d.get("reasoning")
        if reasoning is not None and "Reasoning" not in enabled:
            return jsonify(error="Enable Reasoning department first"),403
        if isinstance(reasoning,dict) and reasoning.get("math_checks") and "Mathematics" not in enabled:
            return jsonify(error="Enable Mathematics department first"),403
        try:
            result=build_plan(d)
        except (ValueError,ArithmeticError,RecursionError) as exc:
            return jsonify(error=str(exc)),400
        cur=con.execute("INSERT INTO plans(goal,input,result) VALUES (?,?,?)",(result["goal"],json.dumps(d),json.dumps(result)))
        return jsonify(id=cur.lastrowid,**result),201

@app.route("/api/decisions",methods=["GET","POST"])
@admin
def decisions_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(decisions=[dict(row) for row in con.execute("SELECT * FROM decisions ORDER BY id DESC LIMIT 50")])
        if request.headers.get("X-Vision-Request")!="1":
            return jsonify(error="Required request header missing"),403
        enabled={row[0] for row in con.execute("SELECT name FROM departments WHERE enabled=1")}
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(error="Invalid decision"),400
        required={"Decision Making","Mathematics"}
        if d.get("plan") is not None: required.add("Planning")
        if d.get("reasoning") is not None or (isinstance(d.get("plan"),dict) and d["plan"].get("reasoning") is not None): required.add("Reasoning")
        if not required<=enabled:
            return jsonify(error="Enable departments: "+", ".join(sorted(required-enabled))),403
        try:
            result=evaluate(d)
        except (ValueError,ArithmeticError,RecursionError) as exc:
            return jsonify(error=str(exc)),400
        cur=con.execute("INSERT INTO decisions(goal,input,result) VALUES (?,?,?)",(result["goal"],json.dumps(d),json.dumps(result)))
        return jsonify(id=cur.lastrowid,approved=False,**result),201

@app.patch("/api/decisions/<int:did>")
@admin
def review_decision(did):
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or type(d.get("approved")) is not bool:
        return jsonify(error="Boolean approved required"),400
    with closing(db()) as con, con:
        cur=con.execute("UPDATE decisions SET approved=? WHERE id=?",(int(d["approved"]),did))
        if not cur.rowcount:
            return jsonify(error="Decision not found"),404
    return jsonify(id=did,approved=d["approved"],execution_enabled=False)

def automation_event(con,tid,event,detail):
    con.execute("INSERT INTO automation_events(task_id,event,detail) VALUES (?,?,?)",(tid,event,json.dumps(detail)))

@app.route("/api/automations",methods=["GET","POST"])
@admin
def automation_registry():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(tasks=[dict(row) for row in con.execute("SELECT * FROM automation_tasks ORDER BY id DESC LIMIT 100")],levels=list(enumerate(LEVELS)),execution_enabled=False)
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
        if not con.execute("SELECT 1 FROM departments WHERE name='Automation' AND enabled=1").fetchone(): return jsonify(error="Enable Automation department first"),403
        try: spec=validate_automation(request.get_json(silent=True))
        except ValueError as exc: return jsonify(error=str(exc)),400
        for key,table in (("plan_id","plans"),("decision_id","decisions")):
            if spec[key] is not None and not con.execute("SELECT 1 FROM "+table+" WHERE id=?",(spec[key],)).fetchone(): return jsonify(error="Reference not found: "+key),404
        cur=con.execute("INSERT INTO automation_tasks(spec) VALUES (?)",(json.dumps(spec),))
        automation_event(con,cur.lastrowid,"registered",spec)
        return jsonify(id=cur.lastrowid,spec=spec,approved=False,execution_enabled=False),201

@app.patch("/api/automations/<int:tid>")
@admin
def automation_review(tid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or type(d.get("approved")) is not bool: return jsonify(error="Boolean approved required"),400
    with closing(db()) as con, con:
        cur=con.execute("UPDATE automation_tasks SET approved=? WHERE id=?",(int(d["approved"]),tid))
        if not cur.rowcount: return jsonify(error="Automation not found"),404
        automation_event(con,tid,"approval_changed",d["approved"])
    return jsonify(id=tid,approved=d["approved"],execution_enabled=False)

@app.post("/api/automations/<int:tid>/preview")
@admin
def automation_preview(tid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    with closing(db()) as con, con:
        if not con.execute("SELECT 1 FROM departments WHERE name='Automation' AND enabled=1").fetchone(): return jsonify(error="Enable Automation department first"),403
        row=con.execute("SELECT spec,approved FROM automation_tasks WHERE id=?",(tid,)).fetchone()
        if not row: return jsonify(error="Automation not found"),404
        spec=json.loads(row[0])
        try: result=preview_automation(spec,request.get_json(silent=True))
        except ValueError as exc: return jsonify(error=str(exc)),400
        decision=con.execute("SELECT approved FROM decisions WHERE id=?",(spec["decision_id"],)).fetchone() if spec["decision_id"] is not None else None
        result.update(approved=bool(row[1]),decision_approved=bool(decision[0]) if decision else None,plan_id=spec["plan_id"],trigger=spec["trigger"])
        automation_event(con,tid,"preview",result)
        return jsonify(result)

@app.get("/api/automations/events")
@admin
def automation_history():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(events=[dict(row) for row in con.execute("SELECT * FROM automation_events ORDER BY id DESC LIMIT 100")])

def agent_event(con,event,detail):
    con.execute("INSERT INTO agent_events(event,detail) VALUES (?,?)",(event,json.dumps(detail)))

@app.route("/api/agents",methods=["GET","POST"])
@admin
def agents_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(agents=[dict(row) for row in con.execute("SELECT * FROM agents ORDER BY id DESC LIMIT 100")],roles=AGENT_ROLES)
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or not isinstance(d.get("name"),str) or not 1<=len(d["name"].strip())<=100 or d.get("role") not in AGENT_ROLES: return jsonify(error="Invalid agent"),400
        try: cur=con.execute("INSERT INTO agents(name,role) VALUES (?,?)",(d["name"].strip(),d["role"]))
        except sqlite3.IntegrityError: return jsonify(error="Duplicate agent"),409
        agent_event(con,"registered",{"agent_id":cur.lastrowid})
        return jsonify(id=cur.lastrowid,enabled=False),201

@app.patch("/api/agents/<int:aid>")
@admin
def agent_control(aid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or type(d.get("enabled")) is not bool: return jsonify(error="Boolean enabled required"),400
    with closing(db()) as con, con:
        cur=con.execute("UPDATE agents SET enabled=? WHERE id=?",(int(d["enabled"]),aid))
        if not cur.rowcount: return jsonify(error="Agent not found"),404
        agent_event(con,"permission_changed",{"agent_id":aid,"enabled":d["enabled"]})
    return jsonify(id=aid,enabled=d["enabled"])

@app.route("/api/agents/runs",methods=["GET","POST"])
@admin
def agent_runs():
    if request.method=="GET":
        with closing(db()) as con:
            con.row_factory=sqlite3.Row
            return jsonify(runs=[dict(row) for row in con.execute("SELECT * FROM agent_runs ORDER BY id DESC LIMIT 50")])
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict): return jsonify(error="Invalid run"),400
    ids=d.get("agent_ids"); auto=d.get("automation_id")
    if not isinstance(ids,list) or not 1<=len(ids)<=4 or any(type(i) is not int or not 1<=i<=2**63-1 for i in ids) or len(set(ids))!=len(ids): return jsonify(error="Invalid agent IDs"),400
    with closing(db()) as con:
        enabled={row[0] for row in con.execute("SELECT name FROM departments WHERE enabled=1")}
        if "Agents" not in enabled or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Agents disabled or AI paused"),403
        agents=[]
        for i in ids:
            row=con.execute("SELECT id,name,role FROM agents WHERE id=? AND enabled=1",(i,)).fetchone()
            if not row or row[2] not in enabled: return jsonify(error="Agent or role department disabled"),403
            agents.append(row)
        if auto is not None:
            if type(auto) is not int or not 1<=auto<=2**63-1 or "Automation" not in enabled or not con.execute("SELECT 1 FROM automation_tasks WHERE id=? AND approved=1",(auto,)).fetchone(): return jsonify(error="Approved automation reference required"),403
        model=selected_model(con)
    try: result=coordinate(agents,d.get("task"),d.get("mode","sequential"),lambda prompt:respond(prompt,model))
    except ValueError as exc: return jsonify(error=str(exc)),400
    result["automation_id"]=auto
    with closing(db()) as con, con:
        cur=con.execute("INSERT INTO agent_runs(input,result) VALUES (?,?)",(json.dumps(d),json.dumps(result)))
        agent_event(con,"run_completed",{"run_id":cur.lastrowid})
        return jsonify(id=cur.lastrowid,approved=False,**result),201

@app.patch("/api/agents/runs/<int:rid>")
@admin
def agent_review(rid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or type(d.get("approved")) is not bool: return jsonify(error="Boolean approved required"),400
    with closing(db()) as con, con:
        cur=con.execute("UPDATE agent_runs SET approved=? WHERE id=?",(int(d["approved"]),rid))
        if not cur.rowcount: return jsonify(error="Run not found"),404
        agent_event(con,"review_changed",{"run_id":rid,"approved":d["approved"]})
    return jsonify(id=rid,approved=d["approved"],execution_enabled=False)

@app.get("/api/agents/events")
@admin
def agent_history():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(events=[dict(row) for row in con.execute("SELECT * FROM agent_events ORDER BY id DESC LIMIT 100")])

@app.get("/api/tools")
@admin
def tools_registry():
    with closing(db()) as con:
        return jsonify(tools=[dict(name=n,enabled=bool(e),department=TOOLS[n]) for n,e in con.execute("SELECT name,enabled FROM tool_registry") if n in TOOLS])

@app.patch("/api/tools/<name>")
@admin
def tool_permission(name):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if name not in TOOLS or not isinstance(d,dict) or type(d.get("enabled")) is not bool: return jsonify(error="Invalid tool or permission"),400
    with closing(db()) as con, con:
        con.execute("UPDATE tool_registry SET enabled=? WHERE name=?",(int(d["enabled"]),name))
        con.execute("INSERT INTO tool_runs(name,status,detail,duration_ms) VALUES (?,?,?,0)",(name,"permission_changed",json.dumps(d["enabled"])))
    return jsonify(name=name,enabled=d["enabled"])

@app.post("/api/tools/<name>/run")
@admin
def tool_run(name):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if name not in TOOLS or not isinstance(d,dict) or d.get("approved") is not True: return jsonify(error="Known tool and explicit approval required"),400
    started=time.monotonic()
    with closing(db()) as con, con:
        enabled={row[0] for row in con.execute("SELECT name FROM departments WHERE enabled=1")}
        if "Tools" not in enabled or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0] or not con.execute("SELECT 1 FROM tool_registry WHERE name=? AND enabled=1",(name,)).fetchone(): return jsonify(error="Tool disabled or AI paused"),403
        try:
            result=execute_tool(con,name,d.get("input"),enabled)
            status="ok"; detail={"result":result}; http=200
        except PermissionError:
            status="denied"; detail={"error":"Required department disabled"}; http=403
        except (ValueError,ArithmeticError,RecursionError,TypeError,KeyError):
            status="invalid"; detail={"error":"Invalid tool input or output"}; http=400
        except Exception:
            status="error"; detail={"error":"Internal tool failed"}; http=500
        cur=con.execute("INSERT INTO tool_runs(name,status,detail,duration_ms) VALUES (?,?,?,?)",(name,status,json.dumps(detail),int((time.monotonic()-started)*1000)))
        return jsonify(id=cur.lastrowid,status=status,**detail),http

@app.get("/api/tools/history")
@admin
def tool_history():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(history=[dict(row) for row in con.execute("SELECT * FROM tool_runs ORDER BY id DESC LIMIT 20")])

def workflow_event(con,wid,event,detail):
    con.execute("INSERT INTO workflow_events(workflow_id,event,detail) VALUES (?,?,?)",(wid,event,json.dumps(detail)))

@app.route("/api/workflows",methods=["GET","POST"])
@admin
def workflows_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(workflows=[dict(row) for row in con.execute("SELECT * FROM workflows ORDER BY id DESC LIMIT 50")])
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
        try: spec=validate_workflow(request.get_json(silent=True))
        except ValueError as exc: return jsonify(error=str(exc)),400
        cur=con.execute("INSERT INTO workflows(spec) VALUES (?)",(json.dumps(spec),))
        workflow_event(con,cur.lastrowid,"registered",{})
        return jsonify(id=cur.lastrowid,spec=spec,approved=False),201

@app.patch("/api/workflows/<int:wid>")
@admin
def workflow_review(wid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or type(d.get("approved")) is not bool: return jsonify(error="Boolean approved required"),400
    with closing(db()) as con, con:
        cur=con.execute("UPDATE workflows SET approved=? WHERE id=?",(int(d["approved"]),wid))
        if not cur.rowcount: return jsonify(error="Workflow not found"),404
        workflow_event(con,wid,"approval_changed",d)
    return jsonify(id=wid,approved=d["approved"])

@app.post("/api/workflows/<int:wid>/run")
@admin
def workflow_execute(wid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or d.get("approved") is not True: return jsonify(error="Explicit run approval required"),400
    with closing(db()) as con:
        row=con.execute("SELECT spec FROM workflows WHERE id=? AND approved=1",(wid,)).fetchone()
        if not row: return jsonify(error="Approved workflow required"),403
        spec=json.loads(row[0])
    def call(name,inp):
        with closing(db()) as con:
            enabled={r[0] for r in con.execute("SELECT name FROM departments WHERE enabled=1")}
            if not {"Workflow","Tools"}<=enabled or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0] or not con.execute("SELECT 1 FROM workflows WHERE id=? AND approved=1",(wid,)).fetchone() or not con.execute("SELECT 1 FROM tool_registry WHERE name=? AND enabled=1",(name,)).fetchone(): raise PermissionError("Execution denied")
            return execute_tool(con,name,inp,enabled)
    started=time.monotonic()
    result=run_workflow(spec,call)
    result["duration_ms"]=int((time.monotonic()-started)*1000)
    with closing(db()) as con, con:
        workflow_event(con,wid,"run_completed",result)
    return jsonify(result)

@app.get("/api/workflows/history")
@admin
def workflow_history():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(events=[dict(row) for row in con.execute("SELECT * FROM workflow_events ORDER BY id DESC LIMIT 10")])

def learning_event(con,pid,event,detail):
    con.execute("INSERT INTO learning_events(proposal_id,event,detail) VALUES (?,?,?)",(pid,event,json.dumps(detail)))

@app.route("/api/learning",methods=["GET","POST"])
@admin
def learning_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(proposals=[dict(row) for row in con.execute("SELECT * FROM learning_proposals ORDER BY id DESC LIMIT 50")])
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
        enabled={r[0] for r in con.execute("SELECT name FROM departments WHERE enabled=1")}
        if "Learning" not in enabled or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Learning disabled or AI paused"),403
        d=request.get_json(silent=True)
        try: spec=assess_learning(con,d,enabled)
        except (ValueError,TypeError,ArithmeticError,RecursionError,KeyError) as exc: return jsonify(error="Invalid learning proposal or evaluation"),400
        parent=d.get("parent_id"); version=1
        if parent is not None:
            if type(parent) is not int or not 1<=parent<=2**63-1: return jsonify(error="Invalid parent"),400
            row=con.execute("SELECT version FROM learning_proposals WHERE id=?",(parent,)).fetchone()
            if not row: return jsonify(error="Parent unavailable"),404
            version=row[0]+1
        cur=con.execute("INSERT INTO learning_proposals(spec,digest,version,parent_id) VALUES (?,?,?,?)",(json.dumps(spec),spec["digest"],version,parent))
        learning_event(con,cur.lastrowid,"registered",{"version":version})
        return jsonify(id=cur.lastrowid,version=version,status="pending",assessment=spec),201

@app.patch("/api/learning/<int:pid>")
@admin
def learning_review(pid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or d.get("action") not in ("approve","reject","feedback","revoke"): return jsonify(error="Invalid action"),400
    try: note=learning_text(d.get("note"),1000)
    except ValueError: return jsonify(error="Review note required"),400
    action=d["action"]
    with closing(db()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        row=con.execute("SELECT spec,status,knowledge_id FROM learning_proposals WHERE id=?",(pid,)).fetchone()
        if not row: return jsonify(error="Proposal unavailable"),404
        spec,status,kid=json.loads(row[0]),row[1],row[2]
        if action=="approve":
            enabled={r[0] for r in con.execute("SELECT name FROM departments WHERE enabled=1")}
            if not {"Learning","Knowledge"}<=enabled or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Learning or Knowledge disabled, or AI paused"),403
            if status!="pending" or spec["checks"].get("math_equal") is False or spec["checks"].get("contradictions"): return jsonify(error="Pending proposal with passing checks required"),409
            if any(fingerprint(r[0])==spec["digest"] for r in con.execute("SELECT content FROM knowledge WHERE approved=1")): return jsonify(error="Duplicate approved knowledge"),409
            cur=con.execute("INSERT INTO knowledge(source_id,title,category,level,content,approved,reviewed_at) VALUES (?,?,?,?,?,1,CURRENT_TIMESTAMP)",(spec["source_id"],spec["title"],spec["category"],"basic",spec["content"]))
            kid=cur.lastrowid; status="approved"
        elif action=="reject":
            if status!="pending": return jsonify(error="Pending proposal required"),409
            status="rejected"
        elif action=="revoke":
            if status!="approved": return jsonify(error="Approved proposal required"),409
            if kid is not None: con.execute("UPDATE knowledge SET approved=0,reviewed_at=CURRENT_TIMESTAMP WHERE id=?",(kid,))
            status="revoked"
        con.execute("UPDATE learning_proposals SET status=?,knowledge_id=? WHERE id=?",(status,kid,pid))
        learning_event(con,pid,action,{"note":note})
        return jsonify(id=pid,status=status,knowledge_id=kid)

@app.get("/api/learning/history")
@admin
def learning_history():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(events=[dict(row) for row in con.execute("SELECT * FROM learning_events ORDER BY id DESC LIMIT 100")])

@app.route("/api/corrections",methods=["GET","POST"])
@admin
def corrections_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(corrections=[dict(r) for r in con.execute("SELECT * FROM corrections ORDER BY id DESC LIMIT 20")])
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
        enabled={r[0] for r in con.execute("SELECT name FROM departments WHERE enabled=1")}
        if "Self Correction" not in enabled or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Correction disabled or AI paused"),403
        d=request.get_json(silent=True)
        try: spec=assess_correction(con,d,enabled)
        except (ValueError,TypeError,ArithmeticError,RecursionError,KeyError): return jsonify(error="Invalid correction or checks"),400
        parent=d.get("parent_id"); version=1
        if parent is not None:
            if type(parent) is not int or not 1<=parent<=2**63-1: return jsonify(error="Invalid parent"),400
            row=con.execute("SELECT spec,version FROM corrections WHERE id=?",(parent,)).fetchone()
            if not row: return jsonify(error="Parent unavailable"),404
            old=json.loads(row[0])
            if (old["target"],old["record_id"])!=(spec["target"],spec["record_id"]): return jsonify(error="Parent target mismatch"),400
            version=row[1]+1
        cur=con.execute("INSERT INTO corrections(spec,version,parent_id) VALUES (?,?,?)",(json.dumps(spec),version,parent))
        con.execute("INSERT INTO correction_events(correction_id,event,note) VALUES (?,?,?)",(cur.lastrowid,"registered","Proposal registered"))
        return jsonify(id=cur.lastrowid,status="pending",version=version,spec=spec),201

@app.patch("/api/corrections/<int:cid>")
@admin
def correction_review(cid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or d.get("action") not in ("approve","reject","apply","rollback"): return jsonify(error="Invalid action"),400
    try: note=learning_text(d.get("note"),1000)
    except ValueError: return jsonify(error="Review note required"),400
    action=d["action"]
    with closing(db()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        row=con.execute("SELECT spec,status FROM corrections WHERE id=?",(cid,)).fetchone()
        if not row: return jsonify(error="Correction unavailable"),404
        spec,status=json.loads(row[0]),row[1]
        if action in ("approve","apply"):
            enabled={r[0] for r in con.execute("SELECT name FROM departments WHERE enabled=1")}
            if "Self Correction" not in enabled or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Correction disabled or AI paused"),403
        if action=="approve":
            if status!="pending" or spec["checks"].get("math_equal") is False or spec["checks"].get("contradictions"): return jsonify(error="Pending correction with passing checks required"),409
            status="approved"
        elif action=="reject":
            if status!="pending": return jsonify(error="Pending correction required"),409
            status="rejected"
        else:
            if spec["target"]!="knowledge": return jsonify(error="Only knowledge corrections can be applied or rolled back"),403
            if action=="apply" and "Knowledge" not in enabled: return jsonify(error="Knowledge disabled"),403
            if status!=("approved" if action=="apply" else "applied"): return jsonify(error="Invalid correction state"),409
            before,after=(spec["original"],spec["replacement"]) if action=="apply" else (spec["replacement"],spec["original"])
            cur=con.execute("UPDATE knowledge SET content=?,approved=0,reviewed_at=NULL WHERE id=? AND content=?",(after,spec["record_id"],before))
            if not cur.rowcount: return jsonify(error="Knowledge changed; review required"),409
            status="applied" if action=="apply" else "rolled_back"
        con.execute("UPDATE corrections SET status=? WHERE id=?",(status,cid))
        con.execute("INSERT INTO correction_events(correction_id,event,note) VALUES (?,?,?)",(cid,action,note))
        return jsonify(id=cid,status=status)

@app.get("/api/corrections/history")
@admin
def correction_history():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(events=[dict(r) for r in con.execute("SELECT * FROM correction_events ORDER BY id DESC LIMIT 100")])

@app.route("/api/improvements",methods=["GET","POST"])
@admin
def improvements_api():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(proposals=[dict(r) for r in con.execute("SELECT * FROM improvements ORDER BY id DESC LIMIT 50")],active_id=con.execute("SELECT active_id FROM improvement_profile WHERE id=1").fetchone()[0])
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
        enabled={r[0] for r in con.execute("SELECT name FROM departments WHERE enabled=1")}
        if "Self Improvement" not in enabled or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Improvement disabled or AI paused"),403
        d=request.get_json(silent=True)
        try: spec=assess_improvement(con,d,enabled)
        except (ValueError,TypeError,ArithmeticError,RecursionError,KeyError): return jsonify(error="Invalid improvement proposal"),400
        parent=d.get("parent_id"); version=1
        if parent is not None:
            if type(parent) is not int or not 1<=parent<=2**63-1: return jsonify(error="Invalid parent"),400
            row=con.execute("SELECT version FROM improvements WHERE id=?",(parent,)).fetchone()
            if not row: return jsonify(error="Parent unavailable"),404
            version=row[0]+1
        cur=con.execute("INSERT INTO improvements(spec,version,parent_id) VALUES (?,?,?)",(json.dumps(spec),version,parent))
        con.execute("INSERT INTO improvement_events(improvement_id,event,note) VALUES (?,?,?)",(cur.lastrowid,"registered","Proposal registered"))
        return jsonify(id=cur.lastrowid,version=version,status="pending",assessment=spec),201

@app.patch("/api/improvements/<int:iid>")
@admin
def improvement_review(iid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or d.get("action") not in ("approve","reject","apply","rollback","feedback"): return jsonify(error="Invalid action"),400
    try: note=learning_text(d.get("note"),1000)
    except ValueError: return jsonify(error="Review note required"),400
    action=d["action"]
    with closing(db()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        row=con.execute("SELECT spec,status,previous_id FROM improvements WHERE id=?",(iid,)).fetchone()
        if not row: return jsonify(error="Proposal unavailable"),404
        spec,status,previous=json.loads(row[0]),row[1],row[2]
        active=con.execute("SELECT active_id FROM improvement_profile WHERE id=1").fetchone()[0]
        if action in ("approve","apply"):
            if not con.execute("SELECT 1 FROM departments WHERE name='Self Improvement' AND enabled=1").fetchone() or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Improvement disabled or AI paused"),403
        if action=="approve":
            if status!="pending" or not spec["eligible"]: return jsonify(error="Eligible pending proposal required"),409
            status="approved"
        elif action=="reject":
            if status!="pending": return jsonify(error="Pending proposal required"),409
            status="rejected"
        elif action=="apply":
            if status!="approved": return jsonify(error="Approved proposal required"),409
            previous=active
            con.execute("UPDATE improvement_profile SET active_id=? WHERE id=1",(iid,))
            status="applied"
        elif action=="rollback":
            if status!="applied" or active!=iid: return jsonify(error="Only active profile can be rolled back"),409
            con.execute("UPDATE improvement_profile SET active_id=? WHERE id=1",(previous,))
            status="rolled_back"
        con.execute("UPDATE improvements SET status=?,previous_id=? WHERE id=?",(status,previous,iid))
        con.execute("INSERT INTO improvement_events(improvement_id,event,note) VALUES (?,?,?)",(iid,action,note))
        return jsonify(id=iid,status=status,active_id=con.execute("SELECT active_id FROM improvement_profile WHERE id=1").fetchone()[0],runtime_modified=False)

@app.get("/api/improvements/metrics")
@admin
def improvement_observed():
    with closing(db()) as con:
        return jsonify(improvement_metrics(con))

@app.get("/api/improvements/history")
@admin
def improvement_history():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(events=[dict(r) for r in con.execute("SELECT * FROM improvement_events ORDER BY id DESC LIMIT 100")])

@app.route("/api/media/engines",methods=["GET","POST"])
@admin
def media_engines():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(capabilities=CAPABILITIES,engines=[dict(r) for r in con.execute("SELECT * FROM media_engines ORDER BY id DESC LIMIT 100")],execution_enabled=False)
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
        d=request.get_json(silent=True)
        try:
            if not isinstance(d,dict) or d.get("capability") not in CAPABILITIES: raise ValueError()
            cur=con.execute("INSERT INTO media_engines(name,model,capability) VALUES (?,?,?)",(learning_text(d.get("name"),100),learning_text(d.get("model"),200),d["capability"]))
        except (ValueError,TypeError,sqlite3.IntegrityError): return jsonify(error="Invalid or duplicate engine"),400
        return jsonify(id=cur.lastrowid,execution_enabled=False),201

@app.route("/api/media/jobs",methods=["GET","POST"])
@admin
def media_jobs():
    with closing(db()) as con, con:
        if request.method=="GET":
            con.row_factory=sqlite3.Row
            return jsonify(jobs=[dict(r) for r in con.execute("SELECT * FROM media_jobs ORDER BY id DESC LIMIT 50")])
        if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
        if not con.execute("SELECT 1 FROM departments WHERE name='Multimedia' AND enabled=1").fetchone() or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Multimedia disabled or AI paused"),403
        try: spec=validate_media(con,request.get_json(silent=True))
        except (ValueError,TypeError): return jsonify(error="Invalid multimedia manifest"),400
        cur=con.execute("INSERT INTO media_jobs(spec) VALUES (?)",(json.dumps(spec),))
        con.execute("INSERT INTO media_events(job_id,event,note) VALUES (?,?,?)",(cur.lastrowid,"registered","Manifest registered"))
        return jsonify(id=cur.lastrowid,status="pending",spec=spec),201

@app.patch("/api/media/jobs/<int:jid>")
@admin
def media_review(jid):
    if request.headers.get("X-Vision-Request")!="1": return jsonify(error="Required request header missing"),403
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or d.get("action") not in ("approve","reject","cancel"): return jsonify(error="Invalid action"),400
    try: note=learning_text(d.get("note"),1000)
    except ValueError: return jsonify(error="Review note required"),400
    with closing(db()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        row=con.execute("SELECT spec,status FROM media_jobs WHERE id=?",(jid,)).fetchone()
        if not row: return jsonify(error="Job unavailable"),404
        spec,status=json.loads(row[0]),row[1]
        action=d["action"]
        if action=="approve":
            if not con.execute("SELECT 1 FROM departments WHERE name='Multimedia' AND enabled=1").fetchone() or con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]: return jsonify(error="Multimedia disabled or AI paused"),403
            if spec["consent_required"]: return jsonify(error="Consent verification not implemented; approval blocked"),403
        if status!="pending" and not (status=="approved" and action=="cancel"): return jsonify(error="Invalid state"),409
        status={"approve":"approved","reject":"rejected","cancel":"cancelled"}[action]
        con.execute("UPDATE media_jobs SET status=? WHERE id=?",(status,jid))
        con.execute("INSERT INTO media_events(job_id,event,note) VALUES (?,?,?)",(jid,action,note))
        return jsonify(id=jid,status=status,execution_enabled=False)

@app.get("/api/media/history")
@admin
def media_history():
    with closing(db()) as con:
        con.row_factory=sqlite3.Row
        return jsonify(events=[dict(r) for r in con.execute("SELECT * FROM media_events ORDER BY id DESC LIMIT 100")])

@app.post("/api/ai")
@admin
def chat():
    if request.headers.get("X-Vision-Request")!="1":
        return jsonify(error="Required request header missing"),403
    data=request.get_json(silent=True)
    prompt=data.get("prompt") if isinstance(data,dict) else None
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>8000:
        return jsonify(error="Invalid prompt"),400
    cid=data.get("conversation_id")
    if cid is not None and (not isinstance(cid,str) or len(cid)!=32):
        return jsonify(error="Invalid conversation ID"),400
    return process_chat(prompt,cid)

def process_chat(prompt,cid,model_response=None,job_scope=None):
    from private_ai.personalities.common_chat import active as personality_active, target as job_target, scoped_notes
    from backend.repositories.queue_authority import processing_allowed
    from private_ai.personalities import collaboration as collab, everyday_skills as everyday, reusable_skills as reusable
    personality=None
    peer=None
    guided=None
    recipe=None
    account=job_scope[0] if job_scope else (g.identity[0] if has_request_context() and getattr(g,"identity",None) else None)
    with closing(db()) as con:
        con.execute("BEGIN")  # consistent context and authorization snapshot
        if cid is not None and not con.execute("SELECT 1 FROM conversations c JOIN conversation_metadata m ON m.conversation_id=c.id WHERE c.id=? AND c.archived=0 AND (m.owner_account_id IS NULL OR m.owner_account_id=?)",(cid,account)).fetchone():
            return jsonify(error="Conversation unavailable"),404
        if con.execute("SELECT paused FROM ai_control WHERE id=1").fetchone()[0]:
            return jsonify(error="Private AI is paused"),503
        if job_scope:
            if not processing_allowed(con,account,job_scope[1]): return jsonify(error='Job no longer active'),409
            personality=job_target(con,account,job_scope[1])
            peer=collab.peer(con,job_scope[1])
            guided=everyday.for_job(con,job_scope[1])
            if guided and guided.startswith("recipe-"):
                recipe=reusable.read(con,account,guided)
                if not recipe or recipe["status"]!="approved":
                    return jsonify(error="Reusable skill approval withdrawn"),409
            if peer and not collab.enabled(con,cid):
                return jsonify(error='AI collaboration is off'),409
        if personality is not None and not personality_active(con,account):
            return jsonify(error='Conversation assistance disabled'),503
        model_response=model_response or (lambda prompt,model: respond(prompt,model,personality=personality) if personality is not None else respond(prompt,model))
        model=selected_model(con)
        proposal_mode=not peer and not guided and cid is not None and permitted(con,'diagnostics')
        route=None
        if job_scope:
            try:
                route=resolve_route(con,job_scope[1])
                model=bound_model(con,job_scope[1])
            except ValueError:
                return jsonify(error="Assistant unavailable or configuration changed"),409
            if route:
                model=route[2]
        memory_on=con.execute("SELECT enabled FROM memory_config WHERE id=1").fetchone()[0]
        # Named chats are private to their chosen profile while peer collaboration is off.
        joined=bool(personality and cid and collab.enabled(con,cid))
        instruction=collab.instruction(peer) if peer else reusable.instruction(recipe,prompt) if recipe else everyday.instruction(guided,prompt) if guided else prompt
        context=load_context(con,cid,account=account,visible_to=None if joined else personality or 'legacy',
                             joined=joined,query=instruction if not peer else peer[1]) if memory_on else []
        durable=retrieve(con,cid,prompt) if memory_on else []
        if personality is not None and memory_on:
            durable=durable+[{'category':'personality_note','content':body,'scope':scope} for scope,body in scoped_notes(con,account,personality)]
        enabled={row[0] for row in con.execute("SELECT name FROM departments WHERE enabled=1")}
        knowledge=retrieve_knowledge(con,prompt) if "Knowledge" in enabled else []
    request_id=secrets.token_hex(16)
    started=time.monotonic()
    try:
        result=dispatch(instruction,enabled,lambda instruction: model_response(knowledge_context(inject(contextualize(instruction+ ('\nIf a read-only system diagnostic is needed, return only JSON with keys capability (diagnostics) and instruction (brief explanation). Otherwise answer normally. No approval is implied.' if proposal_mode else ''),context),durable),knowledge),model),department='Communication' if peer or guided else route[1] if route else None)
    except Exception:
        result={"status":"error","message":"Local model unavailable.","department":classify(prompt)}
    duration_ms=int((time.monotonic()-started)*1000)
    with closing(db()) as con, con:
        if job_scope:
            account,job=job_scope
            con.execute("BEGIN IMMEDIATE")
            allowed=processing_allowed(con,account,job) and con.execute("SELECT 1 FROM messaging_jobs WHERE id=? AND account_id=? AND conversation_id=? AND prompt=?",(job,account,cid,prompt)).fetchone()
            if not allowed or (personality is not None and not personality_active(con,account)):
                return jsonify(error="Job no longer active"),409
            try:
                if resolve_route(con,job)!=route or bound_model(con,job)!=model:
                    return jsonify(error="Assistant configuration changed"),409
            except ValueError:
                return jsonify(error="Assistant configuration changed"),409
        con.execute("INSERT INTO history(prompt,status) VALUES (?,?)",(prompt,result["status"]))
        con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms) VALUES (?,?,?,?,?,?,?)",(request_id,prompt,result["message"],result["department"],model,result["status"],duration_ms))
        if personality is not None:
            con.execute("UPDATE communications SET personality=?,peer_sender=? WHERE request_id=?",(personality,peer[0] if peer else None,request_id))
        if cid is not None:
            con.execute("INSERT INTO conversation_messages(conversation_id,request_id) VALUES (?,?)",(cid,request_id))
            if result["status"]=="ok" and not peer and not guided: auto_proposal(con,cid,account,request_id,result["message"])
        if job_scope:
            con.execute("UPDATE messaging_jobs SET status=?,response=?,request_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND account_id=?",("completed" if result["status"]=="ok" else "failed",result["message"],request_id,job,account))
    return jsonify(**result,request_id=request_id,model=model,duration_ms=duration_ms,conversation_id=cid,context_exchanges=len(context),long_memory_count=len(durable),knowledge_candidates=[{"id":k["id"],"url":k["url"]} for k in knowledge])
install_messaging(app,db,admin,process_chat)

@app.get("/static/shared/pwa/icon-<int:size>.png")
def pwa_icon(size):
    from flask import abort, Response
    from functools import lru_cache
    if size not in (180, 192, 512):
        abort(404)
    return Response(_pwa_icon_bytes(size), mimetype="image/png")

from functools import lru_cache
@lru_cache(maxsize=3)
def _pwa_icon_bytes(size):
    from PIL import Image, ImageDraw
    from io import BytesIO
    image = Image.new("RGB", (512, 512), "#101827")
    ImageDraw.Draw(image).polygon([(100,120),(180,120),(256,340),(332,120),(412,120),(290,400),(222,400)], fill="#e8b84c")
    image = image.resize((size,size), Image.Resampling.LANCZOS)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()

@app.get("/vision-sw.js")
def vision_service_worker():
    response = app.send_static_file("shared/pwa/sw.js")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Service-Worker-Allowed"] = "/"
    return response

@app.get("/healthz")
def healthz():
    try:
        with closing(db()) as con:
            con.execute("SELECT 1").fetchone()
        return jsonify(status="ok")
    except Exception:
        return jsonify(status="unavailable"),503

app.config["MAX_CONTENT_LENGTH"]=32768
if __name__=="__main__":
    app.run(host="127.0.0.1",port=5000,debug=False)

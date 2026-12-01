"""Server-owned shared model selection for both private personalities."""
import os

def selected_model(con):
    row=con.execute("SELECT name FROM model_config WHERE id=1").fetchone()
    return row[0] if row else os.environ.get("VISION_MODEL","")

def resolve_route(con, job):
    """Return captured specialized route only if it remains configured and enabled."""
    route=con.execute("SELECT assistant_id,department,model FROM job_assistant_config WHERE job_id=?",(job,)).fetchone()
    if route is None:
        return None
    current=con.execute("SELECT a.model FROM specialized_assistants a JOIN departments d ON d.name=a.department WHERE a.id=? AND a.department=? AND a.enabled=1 AND d.enabled=1",(route[0],route[1])).fetchone()
    if current is None or (current[0] or selected_model(con)) != route[2]:
        raise ValueError("Assistant configuration changed")
    return route

def schema(con):
    first=not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='job_model_binding'").fetchone()
    con.execute("CREATE TABLE IF NOT EXISTS model_route_revision(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL)")
    con.execute("INSERT OR IGNORE INTO model_route_revision VALUES (1,0)")
    con.execute("CREATE TABLE IF NOT EXISTS job_model_binding(job_id TEXT PRIMARY KEY REFERENCES messaging_jobs(id), model TEXT NOT NULL, revision INTEGER NOT NULL)")
    con.execute("CREATE TRIGGER IF NOT EXISTS p03_model_binding_fixed BEFORE UPDATE ON job_model_binding BEGIN SELECT RAISE(ABORT,'Immutable model binding'); END")
    invalidate="UPDATE model_route_revision SET revision=revision+1 WHERE id=1; UPDATE messaging_jobs SET status='cancelled',response=NULL,updated_at=CURRENT_TIMESTAMP WHERE status IN ('queued','processing');"
    for table,condition in (("model_config","OLD.name IS NOT NEW.name"),("specialized_assistants","OLD.model IS NOT NEW.model OR OLD.enabled IS NOT NEW.enabled OR OLD.department IS NOT NEW.department"),("departments","OLD.enabled IS NOT NEW.enabled OR OLD.name IS NOT NEW.name")):
        for event in ("INSERT","UPDATE","DELETE"):
            when=" WHEN "+condition if event=="UPDATE" else ""
            con.execute(f"CREATE TRIGGER IF NOT EXISTS p03_route_{table}_{event.lower()} AFTER {event} ON {table}{when} BEGIN {invalidate} END")
    if first:
        con.execute("UPDATE messaging_jobs SET status='cancelled',response=NULL WHERE status IN ('queued','processing')")

def bind(con,job):
    route=con.execute("SELECT model FROM job_assistant_config WHERE job_id=?",(job,)).fetchone()
    model=route[0] if route else selected_model(con)
    con.execute("INSERT INTO job_model_binding SELECT ?,?,revision FROM model_route_revision WHERE id=1",(job,model))

def bound_model(con,job):
    row=con.execute("SELECT b.model FROM job_model_binding b JOIN model_route_revision r ON r.id=1 AND r.revision=b.revision WHERE b.job_id=?",(job,)).fetchone()
    if row is None:
        raise ValueError("Model binding missing or stale")
    route=resolve_route(con,job)
    if row[0] != (route[2] if route else selected_model(con)):
        raise ValueError("Model configuration changed")
    return row[0]

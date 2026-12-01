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

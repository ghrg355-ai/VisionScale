"""Real HTTP acceptance for hierarchy revision and content bindings."""
from contextlib import closing
import sqlite3

from tests.integration.test_p02_service_authority import owner, H, BOOTSTRAP
import app as application


def test_changed_instruction_and_stale_revision_denied(owner):
    path, uid, admin = owner
    config = "/api/administration/ai"
    assert admin.patch(config,headers=H,json={"enabled":True,"permissions":{"diagnostics":True}}).status_code == 200
    def propose():
        res=admin.post("/api/administration/approvals",headers=H,json={"capability":"diagnostics","instruction":"Inspect"})
        assert res.status_code==201
        return res.get_json()["id"]
    def approve(aid):
        return admin.patch(f"/api/administration/approvals/{aid}",headers=H,json={"status":"approved"})
    def execute(aid):
        return application.app.test_client().post(f"/api/internal/ai/execute/{aid}",headers={**H,"Authorization":"Bearer "+BOOTSTRAP},json={})
    first=propose()
    assert approve(first).status_code==200
    with closing(sqlite3.connect(path)) as con,con:
        con.execute("UPDATE ai_admin_approvals SET instruction='Changed' WHERE id=?",(first,))
    assert execute(first).status_code==409
    second=propose()
    assert admin.patch(config,headers=H,json={"enabled":True,"permissions":{"research":False}}).status_code==200
    assert approve(second).status_code==409
    third=propose()
    assert approve(third).status_code==200
    assert execute(third).status_code==200
    assert execute(third).status_code==409
    with closing(sqlite3.connect(path)) as con:
        assert con.execute("SELECT approval_id FROM ai_admin_execution").fetchall()==[(third,)]

import json
"""Service credentials and authority mutation tests against real private HTTP routes."""
import sqlite3
from contextlib import closing

import pytest
from werkzeug.security import generate_password_hash

import app as application
from security import authentication
from security.admin_bootstrap import bootstrap_main_admin

H = {"X-Vision-Request": "1"}
BOOTSTRAP = "a" * 40
PASSWORD = "p02-service-test-password"


@pytest.fixture
def owner(tmp_path, monkeypatch):
    path = tmp_path / "service.sqlite"
    monkeypatch.setenv("VISION_DB", str(path))
    monkeypatch.setenv("VISION_LOCAL_HTTP", "1")
    monkeypatch.setenv("VISION_AI_SERVICE_TOKEN", BOOTSTRAP)
    monkeypatch.setenv("VISION_AI_SERVICE_EXPIRY", "")
    with closing(application.db()) as con:
        uid = bootstrap_main_admin(con, generate_password_hash(PASSWORD))
    client = application.app.test_client()
    assert client.post("/api/auth/login", headers=H, json={"username": "admin", "password": PASSWORD}).status_code == 200
    assert client.patch("/api/administration/ai", headers=H, json={"enabled": True, "permissions": {"research": True}}).status_code == 200
    return path, uid, client


def proposal(client, token):
    return client.post("/api/internal/ai/proposals", headers={**H, "Authorization": "Bearer " + token},
                       json={"capability": "research", "instruction": "Test fixture only"})


def test_credential_revoke_rotation_and_separation(owner):
    path, uid, admin = owner
    service = application.app.test_client()
    assert proposal(service, BOOTSTRAP).status_code == 201
    assert proposal(service, admin.get_cookie("vision_session").value).status_code == 401
    revoke = "/api/administration/service-token/revoke"
    assert service.post(revoke, headers={**H, "Authorization": "Bearer " + BOOTSTRAP}, json={"confirm": True}).status_code == 401
    assert admin.post(revoke, headers=H, json={}).status_code == 400
    assert admin.post(revoke, headers=H, json={"confirm": True}).status_code == 200
    assert proposal(service, BOOTSTRAP).status_code == 401
    with closing(sqlite3.connect(path)) as con:
        assert con.execute("SELECT expires FROM ai_service_credentials WHERE id=1").fetchone() == (0,)
    rotate = admin.post("/api/administration/service-token/rotate", headers=H, json={})
    assert rotate.status_code == 200
    token = rotate.get_json()["token"]
    assert proposal(service, token).status_code == 201
    assert proposal(service, BOOTSTRAP).status_code == 401
    assert service.get("/api/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
    assert admin.post(revoke, headers=H, json={"confirm": True}).status_code == 200
    assert proposal(service, token).status_code == 401
    assert proposal(service, BOOTSTRAP).status_code == 401
    assert admin.get("/api/auth/me").status_code == 200


@pytest.mark.parametrize("action", ["rotate", "revoke", "configure", "propose", "review"])
def test_revoked_browser_session_cannot_mutate_authority(owner, monkeypatch, action):
    path, uid, client = owner
    pending = client.post("/api/administration/approvals", headers=H,
                          json={"capability": "research", "instruction": "Test pending approval"})
    assert pending.status_code == 201
    aid = pending.get_json()["id"]
    routes = {
        "rotate": ("POST", "/api/administration/service-token/rotate", {}),
        "revoke": ("POST", "/api/administration/service-token/revoke", {"confirm": True}),
        "configure": ("PATCH", "/api/administration/ai", {"enabled": False, "permissions": {}}),
        "propose": ("POST", "/api/administration/approvals", {"capability": "research", "instruction": "Do not save"}),
        "review": ("PATCH", f"/api/administration/approvals/{aid}", {"status": "approved"}),
    }
    def snapshot(con):
        return [con.execute("SELECT * FROM " + table + " ORDER BY 1").fetchall()
                for table in ("ai_admin_identity", "ai_admin_permissions", "ai_admin_approvals",
                              "ai_service_credentials", "ai_admin_audit")]
    with closing(sqlite3.connect(path)) as con:
        before = snapshot(con)
    real_identity = authentication.identity
    token_hash = authentication.digest(client.get_cookie("vision_session").value)
    changed = False

    def revoke_after_identity(con):
        nonlocal changed
        result = real_identity(con)
        if result and not changed:
            changed = True
            with closing(sqlite3.connect(path)) as other, other:
                other.execute("DELETE FROM auth_sessions WHERE token_hash=?", (token_hash,))
        return result

    monkeypatch.setattr(authentication, "identity", revoke_after_identity)
    method, route, body = routes[action]
    response = client.open(route, method=method, headers=H, json=body)
    assert changed and response.status_code == 401, response.get_json()
    with closing(sqlite3.connect(path)) as con:
        after = snapshot(con)
        assert after[:4] == before[:4]
        assert after[4][:-1] == before[4]
        denial = after[4][-1]
        assert denial[1:3] == ("request_boundary", "request_denied")
        assert json.loads(denial[3]) == {"status": 401, "route": "/api/administration/approvals/<int:aid>" if action == "review" else route, "method": method}


def test_paused_service_cannot_propose(owner):
    path, uid, admin = owner
    with closing(sqlite3.connect(path)) as con, con:
        con.execute("UPDATE ai_control SET paused=1 WHERE id=1")
    assert proposal(application.app.test_client(), BOOTSTRAP).status_code == 403


def test_foreign_requester_cannot_receive_approval(owner):
    path, uid, admin = owner
    with closing(sqlite3.connect(path)) as con, con:
        legacy = con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES('legacy','unused','user')").lastrowid
        aid = con.execute("INSERT INTO ai_admin_approvals(capability,instruction,requested_by) VALUES('research','legacy request',?)",(legacy,)).lastrowid
    assert admin.patch(f"/api/administration/approvals/{aid}",headers=H,json={"status":"approved"}).status_code == 409
    with closing(sqlite3.connect(path)) as con:
        assert con.execute("SELECT status,reviewed_by FROM ai_admin_approvals WHERE id=?",(aid,)).fetchone() == ("pending",None)

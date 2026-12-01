"""Real HTTP regression for authentication changes at the write boundary."""
import sqlite3
from contextlib import closing

import pytest
from werkzeug.security import generate_password_hash

import app as application
from security import authentication
from security.admin_bootstrap import bootstrap_main_admin

H = {"X-Vision-Request": "1"}
PASSWORD = "p02-test-password-123"


@pytest.fixture
def owner(tmp_path, monkeypatch):
    path = tmp_path / "auth.sqlite"
    monkeypatch.setenv("VISION_DB", str(path))
    monkeypatch.setenv("VISION_LOCAL_HTTP", "1")
    with closing(application.db()) as con:
        uid = bootstrap_main_admin(con, generate_password_hash(PASSWORD))
    client = application.app.test_client()
    assert client.post("/api/auth/login", headers=H, json={"username": "admin", "password": PASSWORD}).status_code == 200
    return path, uid, client


@pytest.mark.parametrize("operation", ["password", "logout", "revoke"])
@pytest.mark.parametrize("authority_change", ["revoked", "expired", "disabled"])
def test_mutation_revalidates_after_decorator(owner, monkeypatch, operation, authority_change):
    path, uid, client = owner
    real_identity = authentication.identity
    token = client.get_cookie("vision_session").value
    token_hash = authentication.digest(token)
    with closing(sqlite3.connect(path)) as con:
        previous_hash = con.execute("SELECT password_hash FROM auth_accounts WHERE id=?", (uid,)).fetchone()[0]
        previous_events = con.execute("SELECT count(*) FROM auth_events").fetchone()[0]
    changed = False

    def identity_then_change(con):
        nonlocal changed
        result = real_identity(con)
        if result and not changed:
            changed = True
            with closing(sqlite3.connect(path)) as other, other:
                if authority_change == "revoked":
                    other.execute("DELETE FROM auth_sessions WHERE token_hash=?", (token_hash,))
                elif authority_change == "expired":
                    other.execute("UPDATE auth_sessions SET expires=0 WHERE token_hash=?", (token_hash,))
                else:
                    other.execute("UPDATE auth_accounts SET disabled=1 WHERE id=?", (uid,))
        return result

    monkeypatch.setattr(authentication, "identity", identity_then_change)
    route = {"password": "/api/auth/password", "logout": "/api/auth/logout",
             "revoke": f"/api/auth/accounts/{uid}/revoke"}[operation]
    body = {"old_password": PASSWORD, "new_password": "new-p02-test-password"} if operation == "password" else {}
    response = client.post(route, headers=H, json=body)
    assert changed
    assert response.status_code == 401, response.get_json()
    with closing(sqlite3.connect(path)) as con:
        assert con.execute("SELECT password_hash FROM auth_accounts WHERE id=?", (uid,)).fetchone()[0] == previous_hash
        assert con.execute("SELECT count(*) FROM auth_events").fetchone()[0] == previous_events
        expected = 0 if authority_change == "revoked" else 1
        assert con.execute("SELECT count(*) FROM auth_sessions WHERE token_hash=?", (token_hash,)).fetchone()[0] == expected


def test_singleton_insert_and_promotion_rejected(owner):
    _, uid, _ = owner
    with closing(application.db()) as con, con:
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES('second','unused','admin')")
        legacy = con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES('legacy','unused','user')").lastrowid
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE auth_accounts SET role='admin' WHERE id=?", (legacy,))
        assert con.execute("SELECT id FROM auth_accounts WHERE role='admin'").fetchall() == [(uid,)]
        assert con.execute("SELECT account_id FROM main_admin_identity WHERE id=1").fetchone() == (uid,)


def test_valid_password_change_revokes_all_sessions(owner):
    path, uid, client = owner
    other = application.app.test_client()
    assert other.post("/api/auth/login", headers=H, json={"username": "admin", "password": PASSWORD}).status_code == 200
    assert client.post("/api/auth/password", headers=H, json={"old_password": PASSWORD, "new_password": "new-p02-test-password"}).status_code == 200
    assert other.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    with closing(sqlite3.connect(path)) as con:
        assert con.execute("SELECT count(*) FROM auth_sessions WHERE account_id=?", (uid,)).fetchone() == (0,)
    assert client.post("/api/auth/login", headers=H, json={"username": "admin", "password": PASSWORD}).status_code == 401
    assert client.post("/api/auth/login", headers=H, json={"username": "admin", "password": "new-p02-test-password"}).status_code == 200

from contextlib import closing
from werkzeug.security import generate_password_hash
from app import app, db

def test_microphone_policy_is_only_on_signed_in_assistant_page(tmp_path,monkeypatch):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"voice-policy.db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    with closing(db()) as con,con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
                    (generate_password_hash("voice-policy-test-password"),))
    c=app.test_client()
    for path in ("/login","/assistant"):
        assert "microphone=()" in c.get(path).headers["Permissions-Policy"]
        assert "camera=()" in c.get(path).headers["Permissions-Policy"]
    assert c.post("/api/auth/login",json={"username":"admin","password":"voice-policy-test-password"},
                  headers={"X-Vision-Request":"1"}).status_code==200
    chat=c.get("/assistant")
    assert chat.status_code==200
    assert "microphone=(self)" in chat.headers["Permissions-Policy"]
    assert "camera=(self)" in chat.headers["Permissions-Policy"]
    assert b'id="camera-start"' in chat.data
    assert "on-device-speech-recognition=(self)" in chat.headers["Permissions-Policy"]
    assert b'id="local-voice-start"' in chat.data
    assert b'data-avatar-profile="male"' in chat.data and b'data-avatar-profile="female"' in chat.data
    for path in ("/","/api/conversations"):
        assert "microphone=()" in c.get(path).headers["Permissions-Policy"]
        assert "camera=()" in c.get(path).headers["Permissions-Policy"]

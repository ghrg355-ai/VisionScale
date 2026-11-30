"""Regression checks for private-only deployment."""
import os
import sqlite3
from flask import Flask
from security.authentication import schema, install, digest
from werkzeug.security import generate_password_hash

def test_private_scope(tmp_path, monkeypatch):
    path=tmp_path/"auth.db"
    def db():
        return sqlite3.connect(path)
    with db() as con:
        schema(con)
        con.execute("CREATE TABLE main_admin_identity(id INTEGER PRIMARY KEY, account_id INTEGER)")
        con.execute("INSERT INTO auth_accounts(id,username,password_hash,role) VALUES (1,'admin',?,'admin'),(2,'legacy',?,'user')",(generate_password_hash("test-password-123"),generate_password_hash("test-password-123")))
        con.execute("INSERT INTO main_admin_identity VALUES (1,1)")
        con.execute("INSERT INTO auth_sessions VALUES (?,2,9999999999)",(digest("legacy-token"),))
    monkeypatch.setenv("VISION_ALLOW_REGISTRATION","1")
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    app=Flask(__name__)
    install(app,db)
    client=app.test_client()
    headers={"X-Vision-Request":"1"}
    assert client.post("/api/auth/register",headers=headers,json={"username":"newuser","password":"test-password-123"}).status_code==404
    assert client.post("/api/auth/login",headers=headers,json={"username":"legacy","password":"test-password-123"}).status_code==401
    client.set_cookie("vision_session","legacy-token")
    assert client.get("/api/auth/me").status_code==401
    assert client.post("/api/auth/login",headers=headers,json={"username":"admin","password":"test-password-123"}).status_code==200
    assert client.get("/api/auth/me").json["role"]=="admin"

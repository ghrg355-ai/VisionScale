"""Fresh-process application route audit with obsolete public flags enabled."""
import os
import subprocess
import sys
from pathlib import Path


def test_private_route_contract(tmp_path):
    script = """
from app import app, db
from contextlib import closing
from security.route_policy import route_allowed
from werkzeug.security import generate_password_hash
from backend.services.media_preview_storage import PreviewStorage
from security.authentication import digest
import os
for rule in app.url_map.iter_rules():
    assert rule.rule not in ('/api/auth/register', '/api/media/session'), rule
    view = app.view_functions[rule.endpoint]
    for method in rule.methods:
        assert route_allowed(rule.endpoint, rule.rule, method, getattr(view, '__vision_admin_protected__', False)), (rule, method)
@app.get('/accidental-public')
def accidental_public():
    return 'must not be reachable'
with closing(db()) as con, con:
    admin_id = con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')", (generate_password_hash('private-test-password'),)).lastrowid
    other_id = con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('legacy',?,'user')", (generate_password_hash('private-test-password'),)).lastrowid
    con.execute("INSERT INTO auth_sessions VALUES (?,?,9999999999)", (digest('legacy-token'), other_id))
store = PreviewStorage(os.environ['VISION_PREVIEW_DB'])
own = store.put('user:'+str(admin_id),'image/jpeg',b'private fixture')
foreign = store.put('user:'+str(other_id),'image/jpeg',b'legacy fixture')
client=app.test_client()
headers={'X-Vision-Request':'1'}
assert client.post('/api/auth/register', json={},headers=headers).status_code==404
assert client.post('/api/media/session', json={},headers=headers).status_code==404
assert client.get('/accidental-public').status_code==404
assert client.get('/api/media/previews/'+own).status_code==401
client.set_cookie('vision_session','legacy-token')
assert client.get('/api/media/previews/'+own).status_code==401
assert client.post('/api/auth/login',json={'username':'admin','password':'private-test-password'},headers=headers).status_code==200
assert client.get('/api/media/previews/'+own).data==b'private fixture'
assert client.get('/api/media/previews/'+foreign).status_code==404
assert client.get('/accidental-public').status_code==404
"""
    env={**os.environ,'VISION_DB':str(tmp_path/'app.db'),'VISION_PREVIEW_DB':str(tmp_path/'preview.db'),
         'VISION_MEDIA_PREVIEWS':'1','VISION_MEDIA_PUBLIC':'1','VISION_ALLOW_REGISTRATION':'1',
         'VISION_LOCAL_HTTP':'1'}
    result=subprocess.run([sys.executable,'-c',script],cwd=Path(__file__).resolve().parents[2],
                          env=env,capture_output=True,text=True,timeout=90)
    assert result.returncode==0,result.stdout+result.stderr

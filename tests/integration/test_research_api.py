"""Exercise research routes through the real application and session middleware."""
import json
from contextlib import closing
from hashlib import sha256

import pytest
from werkzeug.security import generate_password_hash
import app as application

H={"X-Vision-Request":"1"}
PASSWORD="test-password-123"

@pytest.fixture
def clients(tmp_path,monkeypatch):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"app.sqlite"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    monkeypatch.setattr(application.app,"testing",True)
    with closing(application.db()) as con, con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES(?,?,'admin')",("owner",generate_password_hash(PASSWORD)))
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES(?,?,'user')",("visitor",generate_password_hash(PASSWORD)))
    anonymous,admin,user=(application.app.test_client() for _ in range(3))
    for client,name,expected in ((admin,"owner",200),(user,"visitor",401)):
        response=client.post("/api/auth/login",json={"username":name,"password":PASSWORD},headers=H)
        assert response.status_code==expected,response.get_json()
    return anonymous,admin,user

ROUTES=[
    ("GET","/api/research/drafts"),("POST","/api/research/drafts"),
    ("GET","/api/research/drafts/missing"),("PATCH","/api/research/drafts/missing"),
    ("POST","/api/research/drafts/missing/approve-claim"),
    ("GET","/api/research/reviewed"),("POST","/api/research/reviewed/missing/revoke"),("POST","/api/research/drafts/purge"),
    ("POST","/api/research/command"),("GET","/api/research/jobs"),("GET","/api/research/jobs/missing"),("POST","/api/research/jobs/missing/stop"),
    ("GET","/api/research/schedules"),("POST","/api/research/schedules"),
    ("PATCH","/api/research/schedules/missing"),
    ("GET","/api/research/skill-proposals"),("POST","/api/research/skill-proposals"),
    ("GET","/api/research/skill-proposals/missing"),
    ("POST","/api/research/skill-proposals/missing/tests"),
    ("GET","/api/research/skill-tests/missing"),("POST","/api/research/skill-proposals/missing/corrections"),("GET","/api/research/skill-capabilities"),("GET","/api/research/skill-policies/missing"),("PATCH","/api/research/skill-policies/missing"),("GET","/api/research/skill-policies/missing/history"),
    ("GET","/api/research/skill-proposals/missing/reviews"),
    ("POST","/api/research/skill-proposals/missing/reviews"),
    ("GET","/api/research/skill-installations"),("POST","/api/research/skill-installations"),
    ("PATCH","/api/research/skill-installations/missing"),
    ("POST","/api/research/skill-installations/missing/run"),
    ("GET","/api/research/skill-versions"),
    ("GET","/api/research/skill-versions/compare"),
    ("POST","/api/research/skill-proposals/missing/rollback"),
]

def test_route_authorization(clients):
    anonymous,admin,user=clients
    for method,path in ROUTES:
        payload = {"json": {}} if method != "GET" else {}
        assert anonymous.open(path,method=method,headers=H,**payload).status_code==401,(method,path)
        assert user.open(path,method=method,headers=H,**payload).status_code==401,(method,path)
        if method!="GET":
            assert admin.open(path,method=method,json={}).status_code==403,(method,path)

def call(client,method,path,status,body=None):
    response=client.open(path,method=method,json=body,headers=H)
    assert response.status_code==status,(method,path,response.status_code,response.get_json())
    return response.get_json()

def test_research_command_and_schedule(clients):
    _,admin,_=clients
    with closing(application.db()) as con:
        assert [tuple(row) for row in con.execute("SELECT version FROM schema_migrations ORDER BY version")]==[(i,) for i in range(1,18)]
    path="/api/research/command"
    data={"message":"/research text normalization"}
    assert call(admin,"POST",path,200,data)["status"]=="confirmation_required"
    with closing(application.db()) as con:
        assert con.execute("SELECT count(*) FROM private_research_jobs").fetchone()[0]==0
    jid=call(admin,"POST",path,202,{**data,"confirm":True})["id"]
    assert call(admin,"GET","/api/research/jobs/"+jid,200)["status"]=="queued"
    base="/api/research/schedules"
    schedule={"command":"research","topic":"Text normalization","cadence":"daily"}
    call(admin,"POST",base,400,schedule)
    sid=call(admin,"POST",base,201,{**schedule,"confirm":True})["id"]
    call(admin,"PATCH",base+"/"+sid,200,{"confirm":True,"action":"pause"})
    assert call(admin,"GET",base,200)["schedules"][0]["status"]=="paused"

def test_authenticated_skill_lifecycle(clients,monkeypatch):
    _,admin,user=clients
    body="Whitespace normalization can remove leading and trailing spaces."
    src={"reference":1,"url":"https://example.com/report","title":"Text processing","text":body,"trusted":False,"normalized_text_sha256":sha256(body.encode()).hexdigest()}
    root="/api/research"
    did=call(admin,"POST",root+"/drafts",201,{"question":"Text normalization","sources":[src]})["id"]
    report=call(admin,"GET",root+"/drafts/"+did,200)["result"]["draft"]["report"]
    spec={"summary":"Strip text","requirements":["Text input"],"implementation_steps":["Strip whitespace"],"test_cases":["Compare output"],"risks":["Input size"],"candidate_ids":[report["claims"][0]["candidate"]["candidate_id"]]}
    corrected={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}
    def fake_respond(prompt,model):
        result=corrected if prompt.startswith("Suggest only a JSON object containing operations and cases") else spec
        return {"status":"ok","message":json.dumps(result)}
    monkeypatch.setattr(application,"respond",fake_respond)
    proposals=root+"/skill-proposals"
    pid=call(admin,"POST",proposals,201,{"confirm":True,"draft_id":did,"report_sha256":report["report_sha256"],"skill_name":"strip","objective":"Normalize text"})["id"]
    p=proposals+"/"+pid
    digest=call(admin,"GET",p,200)["sha256"]
    artifact={"operations":["casefold"],"cases":[{"input":" a ","expected":"a"}]}
    failed_id=call(admin,"POST",p+"/tests",201,{"confirm":True,"proposal_sha256":digest,"artifact":artifact})["id"]
    failed=call(admin,"GET",root+"/skill-tests/"+failed_id,200)
    assert failed["report"]["status"]=="failed"
    correction={"confirm":True,"proposal_sha256":digest,"test_run_id":failed_id,
                "test_report_sha256":failed["report_sha256"]}
    call(user,"POST",p+"/corrections",401,correction)
    call(admin,"POST",p+"/corrections",400,{**correction,"test_report_sha256":"0"*64})
    result=call(admin,"POST",p+"/corrections",201,correction)
    assert result["approval_required"] is True and result["installation_allowed"] is False
    rid=result["id"]
    assert rid!=failed_id
    test=call(admin,"GET",root+"/skill-tests/"+rid,200)
    assert test["report"]["status"]=="passed"
    assert test["correction_depth"]==1
    assert test["report"]["correction_source"]=={"test_run_id":failed_id,"report_sha256":failed["report_sha256"]}
    assert call(admin,"GET",root+"/skill-tests/"+failed_id,200)["report"]["status"]=="failed"
    assert call(admin,"GET",root+"/skill-installations",200)["installations"]==[]
    call(admin,"POST",root+"/skill-installations",409,{"confirm":True,"proposal_id":pid,"review_id":1})
    review={"confirm":True,"proposal_sha256":digest,"decision":"approved","note":"Reviewed","test_run_id":rid,"test_report_sha256":test["report_sha256"],"artifact_sha256":test["report"]["artifact_sha256"],"acknowledge_scope":True}
    review_id=call(admin,"POST",p+"/reviews",201,review)["id"]
    installs=root+"/skill-installations"
    iid=call(admin,"POST",installs,201,{"confirm":True,"proposal_id":pid,"review_id":review_id})["id"]
    run=installs+"/"+iid+"/run"
    inp={"confirm":True,"input":" a "}
    call(admin,"POST",run,409,inp)
    call(admin,"PATCH",installs+"/"+iid,200,{"confirm":True,"enabled":True})
    assert call(admin,"POST",run,200,inp)["output"]=="a"
    call(user,"POST",run,401,inp)
    policy_path=root+"/skill-policies/strip"
    current=call(admin,"GET",policy_path,200)
    assert current["revision"]==0
    history=call(admin,"GET",policy_path+"/history",200)["history"]
    assert len(history)==1 and history[0]["event"]=="created"
    policy={"operations":["strip"],"max_input":10,"max_output":2}
    change={"confirm":True,"expected_revision":0,"policy":policy}
    call(user,"PATCH",policy_path,401,change)
    call(user,"GET",policy_path+"/history",401)
    call(admin,"PATCH",policy_path,400,{"expected_revision":0,"policy":policy})
    call(admin,"PATCH",policy_path,409,{**change,"policy":dict(policy,network=True)})
    assert call(admin,"PATCH",policy_path,200,change)=={"revision":1,"policy":policy}
    call(admin,"PATCH",policy_path,409,change)
    assert call(admin,"GET",installs,200)["installations"][0]["enabled"]==0
    call(admin,"POST",run,409,inp)
    call(admin,"PATCH",installs+"/"+iid,200,{"confirm":True,"enabled":True})
    assert call(admin,"POST",run,200,inp)["output"]=="a"
    call(admin,"POST",run,409,{"confirm":True,"input":"abc"})
    call(admin,"POST",run,409,{"confirm":True,"input":"a"*11})
    assert [entry["revision"] for entry in call(admin,"GET",policy_path+"/history",200)["history"]]==[1,0]
    with closing(application.db()) as con,con:
        con.execute("UPDATE ai_control SET paused=1 WHERE id=1")
    call(admin,"POST",run,503,inp)
    with closing(application.db()) as con,con:
        con.execute("UPDATE ai_control SET paused=0 WHERE id=1")
    call(admin,"POST",p+"/reviews",201,{"confirm":True,"proposal_sha256":digest,"decision":"revoked","note":"Withdrawn"})
    call(admin,"POST",run,409,inp)
    assert call(admin,"GET",installs,200)["installations"][0]["enabled"]==0


def test_authenticated_queue_recovers_expired_job(clients):
    _,admin,user=clients
    path="/api/research/command"
    data={"message":"/research text normalization","confirm":True}
    ids=[call(admin,"POST",path,202,data)["id"] for _ in range(5)]
    call(admin,"POST",path,400,data)
    with closing(application.db()) as con,con:
        con.execute("UPDATE private_research_jobs SET status='running',updated_at=datetime('now','-2 hours') WHERE id=?",(ids[0],))
    new=call(admin,"POST",path,202,data)["id"]
    assert call(admin,"GET","/api/research/jobs/"+ids[0],200)["status"]=="failed"
    assert call(admin,"GET","/api/research/jobs/"+new,200)["status"]=="queued"
    call(user,"GET","/api/research/jobs/"+new,401)
    with closing(application.db()) as con:
        assert con.execute("SELECT count(*) FROM private_research_jobs WHERE status IN ('queued','running')").fetchone()[0]==5


def test_research_dashboard_access(clients):
    anonymous,admin,user=clients
    assert anonymous.get("/").status_code==302
    assert user.get("/").status_code==302
    response=admin.get("/")
    assert response.status_code==200
    assert b"Private research status" in response.data
    assert b"Queued jobs" in response.data
    assert b"Active schedules" in response.data


def test_research_task_history_api(clients):
    _,admin,_=clients
    path="/api/research/jobs"
    jid=call(admin,"POST","/api/research/command",202,{"message":"/research testing","confirm":True})["id"]
    assert [job["id"] for job in call(admin,"GET",path+"?status=queued&limit=1",200)["jobs"]]==[jid]
    assert call(admin,"GET",path+"?status=failed",200)["jobs"]==[]
    for query in ("limit=0","limit=101","limit=invalid","status=invalid"):
        call(admin,"GET",path+"?"+query,400)


def test_stop_research_task_api(clients):
    _,admin,_=clients
    jid=call(admin,"POST","/api/research/command",202,{"message":"/research stop test","confirm":True})["id"]
    path="/api/research/jobs/"+jid+"/stop"
    call(admin,"POST",path,400,{})
    assert call(admin,"POST",path,200,{"confirm":True})["status"]=="failed"
    call(admin,"POST",path,409,{"confirm":True})

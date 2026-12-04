from contextlib import closing
from hashlib import sha256
import json

import pytest
from werkzeug.security import generate_password_hash
from app import app, db
from private_ai.knowledge.research_store import save_draft
from private_ai.personalities import upgrade_staging

H={"X-Vision-Request":"1"}
CID="1"*32
DID="2"*32
JOB="3"*32
SOURCE="4"*32
PATH="apps/static/assistant/css/assistant.css"
CSS=b":root{--accent:#111111}\n.title{color:var(--accent)}\n"

@pytest.fixture
def staging_plan(tmp_path,monkeypatch):
    db_path=tmp_path/"plans.sqlite"
    monkeypatch.setenv("VISION_DB",str(db_path))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    with closing(db()) as con,con:
        account=con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
                            (generate_password_hash("test-password-123"),)).lastrowid
        con.execute("INSERT INTO conversations(id,title) VALUES (?,?)",(CID,"Theme plan"))
        con.execute("UPDATE conversation_metadata SET owner_account_id=? WHERE conversation_id=?",(account,CID))
        con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms) VALUES (?,?,?,?,?,?,?)",
                    (SOURCE,"Improve theme","Change a local accent colour.","Communication","fixture","ok",0))
        payload=json.dumps({"target":"website","implementer":"female","limits":"Test only"})
        con.execute("INSERT INTO ai_upgrade_chat_drafts(id,conversation_id,account_id,payload,digest) VALUES(?,?,?,?,?)",
                    (DID,CID,account,payload,"f"*64))
    text="A legible interface uses sufficient contrast to distinguish text."
    with closing(db()) as con:
        report_id=save_draft(con,str(account),"Readable themes",
            [{"reference":1,"url":"https://example.org/styles","title":"Mock design note","text":text,"trusted":False,
              "normalized_text_sha256":sha256(text.encode()).hexdigest()}],[])
        with con:
            con.execute("INSERT INTO private_research_jobs(id,owner_id,command,topic,status,draft_id) VALUES(?,?,?,?,?,?)",
                        (JOB,str(account),"research","Readable themes","completed",report_id))
            con.execute("INSERT INTO ai_upgrade_research_scope VALUES(?,?,?,?)",(DID,JOB,"Readable themes",'["example.org"]'))
    c=app.test_client()
    assert c.post("/api/auth/login",headers=H,json={"username":"admin","password":"test-password-123"}).status_code==200
    route=f"/api/conversations/{CID}/upgrade-drafts/{DID}/development"
    response=c.post(route,headers=H,json={"digest":"f"*64,"files":[PATH],"changes":"Improve contrast",
        "tests":"Compare color and check the original file is preserved","rollback":"Use unchanged original"})
    assert response.status_code==201,response.get_json()
    plan=response.get_json()["plan"]
    source=tmp_path/"source";base=source/PATH;base.parent.mkdir(parents=True);base.write_bytes(CSS)
    output=tmp_path/"output";output.mkdir()
    data={"files":[{"path":PATH,"base_sha256":sha256(CSS).hexdigest(),"variables":{"--accent":"#22AA44"}}]}
    args=(db_path,account,CID,DID,plan["id"],plan["digest"],source,output)
    return c, route+"/"+plan["id"]+"/decision",plan,data,args,base,output

def test_stages_only_approved_theme_and_never_changes_repository(staging_plan):
    c,route,plan,data,args,base,output=staging_plan
    with pytest.raises(ValueError,match="approval"):
        upgrade_staging.stage(*args,data)
    assert list(output.iterdir())==[]
    approved=c.post(route,headers=H,json={"digest":plan["digest"],"decision":"approve","confirm":True})
    assert approved.get_json()["plan"]["status"]=="approved_for_staging"
    bundle,report=upgrade_staging.stage(*args,data)
    assert base.read_bytes()==CSS and (bundle/"before"/PATH).read_bytes()==CSS
    changed=(bundle/"candidate"/PATH).read_bytes()
    assert changed.startswith(CSS) and b"--accent: #22aa44;" in changed
    assert report["validated_files"][0]["candidate_sha256"]==sha256(changed).hexdigest()
    assert report["implementer"]=="female" and report["deployment_authorized"] is False
    assert report["generated_code_executed"] is False and report["browser_tests_run"] is False
    assert json.loads((bundle/"report.json").read_text())==report
    revoked=c.post(route,headers=H,json={"digest":plan["digest"],"decision":"revoke","confirm":True})
    assert revoked.get_json()["plan"]["status"]=="revoked"
    with pytest.raises(ValueError,match="approval"):
        upgrade_staging.stage(*args,data)

def test_bad_hash_bad_variable_and_revocation_race_publish_nothing(staging_plan,monkeypatch):
    c,route,plan,data,args,base,output=staging_plan
    assert c.post(route,headers=H,json={"digest":plan["digest"],"decision":"approve","confirm":True}).status_code==200
    item=data["files"][0]
    bad={"files":[{**item,"variables":{"--accent":"url(https://outside.example/style)"}}]}
    with pytest.raises(ValueError,match="simple hex colors"):
        upgrade_staging.stage(*args,bad)
    with pytest.raises(ValueError,match="starting version"):
        upgrade_staging.stage(*args,{"files":[{**item,"base_sha256":"0"*64}]})
    original=upgrade_staging._approved
    count=0
    def recheck(*args,**kwargs):
        nonlocal count
        count+=1
        if count==2:
            assert c.post(route,headers=H,json={"digest":plan["digest"],"decision":"revoke","confirm":True}).status_code==200
        return original(*args,**kwargs)
    monkeypatch.setattr(upgrade_staging,"_approved",recheck)
    with pytest.raises(ValueError,match="approval"):
        upgrade_staging.stage(*args,data)
    assert list(output.iterdir())==[] and base.read_bytes()==CSS

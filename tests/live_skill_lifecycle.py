"""Live model acceptance for bounded skill proposal, correction and human approval.
Uses an ephemeral application database; never executes generated code.
"""
import os
import tempfile
from contextlib import closing
from hashlib import sha256
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app,db
from private_ai.models.private_ai import installed_models

H={"X-Vision-Request":"1"}
ROOT="/api/research"


def call(client,method,path,status,body=None):
    response=client.open(path,method=method,json=body,headers=H)
    assert response.status_code==status,(method,path,response.status_code,response.get_json())
    return response.get_json()


def main():
    assert os.environ["VISION_MODEL"] in installed_models()
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/skill-live.sqlite","VISION_LOCAL_HTTP":"1"}):
        with closing(db()) as con,con:
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES(?,?,'admin')",
                        ("live_skill_owner",generate_password_hash("live-skill-test-password")))
        admin=app.test_client()
        call(admin,"POST","/api/auth/login",200,{"username":"live_skill_owner","password":"live-skill-test-password"})
        text="Whitespace normalization removes leading and trailing whitespace while preserving the text."
        source={"reference":1,"url":"https://example.com/normalization","title":"Text normalization fixture",
                "text":text,"trusted":False,"normalized_text_sha256":sha256(text.encode()).hexdigest()}
        did=call(admin,"POST",ROOT+"/drafts",201,{"question":"Text whitespace normalization","sources":[source]})["id"]
        report=call(admin,"GET",ROOT+"/drafts/"+did,200)["result"]["draft"]["report"]
        pid=call(admin,"POST",ROOT+"/skill-proposals",201,{"confirm":True,"draft_id":did,
                 "report_sha256":report["report_sha256"],"skill_name":"live_strip",
                 "objective":"Strip leading and trailing whitespace, preserving case."})["id"]
        path=ROOT+"/skill-proposals/"+pid
        proposal=call(admin,"GET",path,200)
        assert proposal["spec"]["execution_allowed"] is False
        assert proposal["spec"]["installation_allowed"] is False
        digest=proposal["sha256"]
        cases=[{"input":" A ","expected":"A"},{"input":"  বাংলা  ","expected":"বাংলা"}]
        failed=call(admin,"POST",path+"/tests",201,{"confirm":True,"proposal_sha256":digest,
                    "artifact":{"operations":["casefold"],"cases":cases}})["id"]
        before=call(admin,"GET",ROOT+"/skill-tests/"+failed,200)
        assert before["report"]["status"]=="failed"
        correction=call(admin,"POST",path+"/corrections",201,{"confirm":True,"proposal_sha256":digest,
                        "test_run_id":failed,"test_report_sha256":before["report_sha256"]})
        assert correction["approval_required"] is True and correction["installation_allowed"] is False
        rid=correction["id"]
        result=call(admin,"GET",ROOT+"/skill-tests/"+rid,200)
        assert result["report"]["status"]=="passed","Live model did not correct the failed artifact"
        assert result["correction_depth"]==1
        assert result["report"]["correction_source"]=={"test_run_id":failed,"report_sha256":before["report_sha256"]}
        installs=ROOT+"/skill-installations"
        assert call(admin,"GET",installs,200)["installations"]==[]
        call(admin,"POST",installs,409,{"confirm":True,"proposal_id":pid,"review_id":1})
        review=call(admin,"POST",path+"/reviews",201,{"confirm":True,"decision":"approved","note":"Live test human-approval simulation",
                    "proposal_sha256":digest,"test_run_id":rid,"test_report_sha256":result["report_sha256"],
                    "artifact_sha256":result["report"]["artifact_sha256"],"acknowledge_scope":True})["id"]
        iid=call(admin,"POST",installs,201,{"confirm":True,"proposal_id":pid,"review_id":review})["id"]
        run=installs+"/"+iid+"/run"
        payload={"confirm":True,"input":" A "}
        call(admin,"POST",run,409,payload)
        call(admin,"PATCH",installs+"/"+iid,200,{"confirm":True,"enabled":True})
        assert call(admin,"POST",run,200,payload)["output"]=="A"
        call(admin,"POST",path+"/reviews",201,{"confirm":True,"decision":"revoked","note":"End live test","proposal_sha256":digest})
        call(admin,"POST",run,409,payload)
        assert call(admin,"GET",ROOT+"/skill-tests/"+failed,200)["report"]["status"]=="failed"
    print("Live skill proposal, correction, explicit approval, execution and revocation verified")


if __name__=="__main__":
    main()

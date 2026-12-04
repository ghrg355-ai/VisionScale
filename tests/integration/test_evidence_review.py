from contextlib import closing
from hashlib import sha256
from werkzeug.security import generate_password_hash
from app import app, db

H={"X-Vision-Request":"1"}

def test_same_wording_and_disagreement_clues_stay_unverified(tmp_path,monkeypatch):
    monkeypatch.setenv("VISION_DB",str(tmp_path/"evidence.db"))
    monkeypatch.setenv("VISION_LOCAL_HTTP","1")
    with closing(db()) as con,con:
        con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",
                    (generate_password_hash("test-password-123"),))
    c=app.test_client()
    assert c.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code==200
    def source(ref,host,body):
        return dict(reference=ref,url="https://"+host+"/study",title="Source "+str(ref),text=body,trusted=False,
                    normalized_text_sha256=sha256(" ".join(body.split()).encode()).hexdigest())
    topic="Memory timing in an example computing lesson"
    line="The reference run completed the memory task in 24 seconds."
    texts=[source(1,"one.example.com",line),source(2,"two.example.com",line+" A second note describes the fixture separately."),
           source(3,"three.example.com","The reference run completed the memory task in 40 seconds."),
           source(4,"four.example.com","A separate paragraph describes keyboard shortcuts in a text editor.")]
    response=c.post("/api/research/drafts",json={"question":topic,"sources":texts,"proposals":[]},headers=H)
    assert response.status_code==201,response.get_json()
    rid=response.get_json()["id"];base="/api/research/drafts/"+rid
    report=c.get(base).get_json()["result"]["draft"]["report"]
    claim=next(x["candidate"] for x in report["claims"] if x["candidate"]["reference"]==1)
    route=base+"/comparison?claim="+claim["candidate_id"]
    assert app.test_client().get(route).status_code in (401,403)
    assert c.get(base+"/comparison?claim="+"0"*64).status_code==404
    result=c.get(route).get_json()["comparison"]
    assert result["status"]=="unverified" and result["independent_agreement_verified"] is False
    assert result["report_sha256"]==report["report_sha256"]
    assert result["origin"]["quote"]==line
    assert {x["reference"]:x["signal"] for x in result["nearby"]}=={
        2:"matching_wording",3:"different_numbers_in_related_wording"}
    assert result["proposed_relations"]==[]
    assert len(result["warnings"])==2
    proposals=[{"candidate_id":claim["candidate_id"],"reference":s["reference"],"start":0,"end":len(s["text"]),
                "relation":relation,"rationale":"Synthetic rationale","exact_source_sha256":sha256(s["text"].encode()).hexdigest()}
               for s,relation in ((texts[1],"supports"),(texts[2],"contradicts"))]
    disputed=c.post("/api/research/drafts",json={"question":topic,"sources":texts,"proposals":proposals},headers=H)
    assert disputed.status_code==201
    result2=c.get("/api/research/drafts/"+disputed.get_json()["id"]+"/comparison?claim="+claim["candidate_id"]).get_json()["comparison"]
    assert {x["proposed_relation"] for x in result2["proposed_relations"]}=={"supports","contradicts"}
    assert all(x["review_status"]=="unreviewed" for x in result2["proposed_relations"])
    assert any("support and contradiction" in x for x in result2["warnings"])
    assert c.get(base).get_json()["result"]["draft"]["report"]==report
    assert c.get("/api/research/reviewed").get_json()["entries"]==[]
    with closing(db()) as con,con:
        con.execute("UPDATE research_draft_sources SET source_text=source_text||' altered' WHERE draft_id=? AND reference=2",(rid,))
    assert c.get(route).status_code==400

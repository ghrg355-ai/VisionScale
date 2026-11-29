from hashlib import sha256
import pytest
from private_ai.research.claim_extract import extract_claim_candidates
from private_ai.research.claim_evidence import assess_claim_evidence

def source(ref, text):
    return {"reference":ref, "url":"https://example.com/"+str(ref),
            "text":text, "trusted":False,
            "normalized_text_sha256":sha256(" ".join(text.split()).encode()).hexdigest()}

def fixture():
    sources = [source(1,"The published specification states that the device has eight ports."),
               source(2,"Independent testing reports that the device has only six ports.")]
    claim = extract_claim_candidates(sources)["candidates"][0]
    def proposal(ref, relation):
        body = sources[ref-1]["text"]
        return {"candidate_id":claim["candidate_id"], "reference":ref,
                "start":0, "end":len(body), "relation":relation,
                "rationale":"Proposed comparison requires review.",
                "exact_source_sha256":sha256(body.encode()).hexdigest()}
    return sources, proposal

def test_opposing_evidence_remains_unreviewed():
    sources, proposal = fixture()
    result = assess_claim_evidence(sources,[proposal(1,"supports"),proposal(2,"contradicts")])
    assert result["verification"] == "not_assessed"
    assert result["assessments"][0]["origin_source"] is True
    assert result["assessments"][1]["origin_source"] is False
    assert result["assessments"][1]["quote"] == sources[1]["text"]
    assert all(a["review_status"] == "unreviewed" and not a["trusted"] for a in result["assessments"])
    assert result["claims"][0]["proposed_counts"] == {"supports":1,"contradicts":1,"inconclusive":0}
    assert result["claims"][0]["cross_source_references"] == [2]

@pytest.mark.parametrize("change", [{"candidate_id":"unknown"}, {"reference":99},
    {"start":-1}, {"end":9999}, {"start":True}, {"relation":"verified"},
    {"rationale":""}, {"exact_source_sha256":"0"*64}])
def test_invalid_proposal(change):
    sources, proposal = fixture()
    with pytest.raises(ValueError):
        assess_claim_evidence(sources,[{**proposal(2,"inconclusive"),**change}])

def test_conflicting_duplicate_span_rejected():
    sources, proposal = fixture()
    with pytest.raises(ValueError):
        assess_claim_evidence(sources,[proposal(2,"supports"),proposal(2,"contradicts")])

def test_stale_source_rejected():
    sources, proposal = fixture()
    item = proposal(2,"supports")
    sources[1]["text"] += " Changed."
    with pytest.raises(ValueError):
        assess_claim_evidence(sources,[item])

def test_empty_proposals_are_not_verified():
    sources, _ = fixture()
    report = assess_claim_evidence(sources,[])
    assert report["assessments"] == []
    assert report["status"] == "draft"

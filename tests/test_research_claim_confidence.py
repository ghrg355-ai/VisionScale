from hashlib import sha256
import pytest
from private_ai.research.claim_extract import extract_claim_candidates
from private_ai.research.claim_confidence import assess_confidence

def source(ref, body):
    return {"reference":ref, "url":"https://example.com/"+str(ref), "text":body,
            "trusted":False, "normalized_text_sha256":sha256(" ".join(body.split()).encode()).hexdigest()}

def fixture():
    sources = [source(1,"The technical specification describes eight available ports."),
               source(2,"The independent report describes six available ports.")]
    claim = extract_claim_candidates(sources)["candidates"][0]
    def proposal(ref, relation, start=0, end=None):
        text = sources[ref-1]["text"]
        return {"candidate_id":claim["candidate_id"], "reference":ref,
                "start":start, "end":len(text) if end is None else end,
                "relation":relation, "rationale":"Requires semantic review.",
                "exact_source_sha256":sha256(text.encode()).hexdigest()}
    return sources, proposal

@pytest.mark.parametrize("relations, expected", [
    ([], "no_assessment"),
    ([(1,"supports")], "origin_only_support"),
    ([(2,"supports")], "proposed_cross_source_support"),
    ([(2,"contradicts")], "proposed_contradiction"),
    ([(1,"supports"),(2,"contradicts")], "conflicting_proposals"),
    ([(2,"inconclusive")], "inconclusive"),
])
def test_status_never_promotes(relations, expected):
    sources, proposal = fixture()
    result = assess_confidence(sources,[proposal(ref, rel) for ref,rel in relations])
    claim = result["claims"][0]
    assert claim["status"] == expected
    assert claim["confidence"] == "undetermined"
    assert claim["confirmed_independent_support_count"] == 0
    assert claim["review_required"]
    assert not claim["eligible_for_knowledge_promotion"]
    assert result["verification"] == "unverified"

def test_count_unique_refs_and_dependency():
    sources, proposal = fixture()
    result = assess_confidence(sources,[proposal(2,"supports",0,10),proposal(2,"supports",11,30)])
    claim = result["claims"][0]
    assert claim["external_support_references"] == [2]
    assert "possible_source_dependency" in claim["uncertainty_flags"]

def test_conflicting_spans_same_source():
    sources, proposal = fixture()
    result = assess_confidence(sources,[proposal(2,"supports",0,10),proposal(2,"contradicts",11,30)])
    claim = result["claims"][0]
    assert claim["status"] == "conflicting_proposals"
    assert "conflicting_proposals_within_source" in claim["uncertainty_flags"]

def test_stale_evidence_rejected():
    sources, proposal = fixture()
    p = proposal(2,"supports")
    sources[1]["text"] += " Modified."
    with pytest.raises(ValueError):
        assess_confidence(sources,[p])

from hashlib import sha256
import json
import pytest
from private_ai.research.claim_extract import extract_claim_candidates
from private_ai.research.verification_report import build_verification_report

def source(ref, body):
    return {"reference":ref,"url":"https://example.com/"+str(ref),
            "title":"Technical report","text":body,"trusted":False,
            "normalized_text_sha256":sha256(" ".join(body.split()).encode()).hexdigest()}

def fixture():
    sources = [source(1,"The specification states that eight ports are available."),
               source(2,"The testing report states that only six ports are available.")]
    claim = extract_claim_candidates(sources)["candidates"][0]
    body = sources[1]["text"]
    proposals = [{"candidate_id":claim["candidate_id"],"reference":2,
                  "start":0,"end":len(body),"relation":"contradicts",
                  "rationale":"Requires independent review.",
                  "exact_source_sha256":sha256(body.encode()).hexdigest()}]
    return sources, proposals

def test_report_preserves_provenance_and_uncertainty():
    sources, proposals = fixture()
    report = build_verification_report("Device specification",sources,proposals)
    claim = report["claims"][0]
    assert claim["evidence"][0]["quote"] == sources[1]["text"]
    assert claim["assessment"]["status"] == "proposed_contradiction"
    assert report["summary"]["verified_claim_count"] == 0
    assert report["summary"]["proposal_count"] == 1
    assert report["status"] == "awaiting_review"
    assert report["approval_required"]
    assert not report["eligible_for_knowledge_promotion"]
    assert not report["eligible_for_skill_installation"]
    assert report["trusted"] is False

def test_report_fingerprint_deterministic():
    sources, proposals = fixture()
    report = build_verification_report("Question",sources,proposals)
    assert report == build_verification_report("Question",sources,proposals)
    digest = report.pop("report_sha256")
    canonical = json.dumps(report,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    assert digest == sha256(canonical.encode()).hexdigest()
    assert digest != build_verification_report("Other question",sources,proposals)["report_sha256"]

def test_stale_proposals_fail():
    sources, proposals = fixture()
    sources[1]["text"] += " Altered."
    with pytest.raises(ValueError):
        build_verification_report("Question",sources,proposals)

def test_empty_report_not_verified():
    report = build_verification_report("Question",[],[])
    assert report["summary"]["claim_count"] == 0
    assert report["verification"] == "unverified"
    assert report["status"] == "awaiting_review"

@pytest.mark.parametrize("question", ["", " ", None, "x"*4001])
def test_invalid_question(question):
    with pytest.raises(ValueError):
        build_verification_report(question,[],[])

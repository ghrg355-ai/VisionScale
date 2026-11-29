import pytest
from private_ai.research.evidence_compare import compare_evidence

TEXT = " ".join("word" + str(i) for i in range(40))

def source(ref, host, text):
    return {"reference": ref, "url": "https://" + host + "/article",
            "text": text, "trusted": False}

def test_republication_flag_not_truth():
    result = compare_evidence([source(1,"example.com",TEXT),
                               source(2,"example.org",TEXT+" extra")])
    pair = result["comparisons"][0]
    assert pair["possible_republication"]
    assert pair["lexical_overlap"] > 0.8
    assert pair["independence"] == "unknown"
    assert pair["claim_agreement"] == "not_assessed"
    assert result["distinct_hostnames"] == 2
    assert result["verification"] == "unverified"

def test_same_host_short_text():
    result = compare_evidence([source(1,"example.com","short text"),
                               source(2,"example.com","short text")])
    pair = result["comparisons"][0]
    assert pair["same_hostname"]
    assert pair["lexical_overlap"] is None
    assert not pair["possible_republication"]

def test_disjoint_text_not_independence():
    result = compare_evidence([source(1,"example.com",TEXT),
                               source(2,"example.org"," ".join("other"+str(i) for i in range(40)))])
    pair = result["comparisons"][0]
    assert pair["lexical_overlap"] == 0
    assert pair["independence"] == "unknown"

def test_duplicate_reference_and_trust_rejected():
    item = source(1,"example.com",TEXT)
    with pytest.raises(ValueError):
        compare_evidence([item,item])
    with pytest.raises(ValueError):
        compare_evidence([{**item,"trusted":True}])

def test_empty_report():
    assert compare_evidence([])["comparisons"] == []

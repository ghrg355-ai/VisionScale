from hashlib import sha256
import pytest
from private_ai.research.source_credibility import assess_source, assess_sources

def sample():
    return {"reference":1, "url":"https://example.com/report", "text":"Example  text",
            "normalized_text_sha256":sha256(b"Example text").hexdigest(),
            "retrieved_at":"2026-11-29T12:00:00+00:00", "trusted":False}

def test_matching_digest_is_not_verified_truth():
    result = assess_source(sample())
    assert result["normalized_text_integrity"] == "matches"
    assert result["retrieval_timestamp"] == "recorded"
    assert result["publisher_identity"] == "unverified"
    assert result["source_kind"] == "unknown"
    assert result["claim_verification"] == "not_assessed"
    assert not result["trusted"]
    assert result["review_required"]

def test_modified_text_detected():
    assert assess_source({**sample(),"text":"Changed"})["normalized_text_integrity"] == "mismatch"

@pytest.mark.parametrize("value", [None, 123, "é"*64, "0"*64])
def test_missing_or_bad_hash(value):
    assert assess_source({**sample(),"normalized_text_sha256":value})["normalized_text_integrity"] == (
        "missing" if value is None else "mismatch")

@pytest.mark.parametrize("timestamp", ["2026-11-29T12:00:00", "not a date", 42])
def test_bad_timestamp(timestamp):
    assert assess_source({**sample(),"retrieved_at":timestamp})["retrieval_timestamp"] == "invalid"

def test_invalid_source_and_duplicates():
    with pytest.raises(ValueError):
        assess_source({**sample(),"trusted":True})
    with pytest.raises(ValueError):
        assess_source({**sample(),"url":"https://user:pass@example.com/"})
    with pytest.raises(ValueError):
        assess_sources([sample(),sample()])
    assert assess_sources([]) == []

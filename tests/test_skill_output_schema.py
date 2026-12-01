import json

import pytest

from private_ai.models.private_ai import generation_payload
from private_ai.models.skill_output_schema import PROPOSAL_PREFIX, CORRECTION_PREFIX


def test_proposal_schema_binds_actual_evidence():
    ids = ["a" * 64, "b" * 64]
    prompt = PROPOSAL_PREFIX + " DATA: " + json.dumps({"candidates": [{"candidate_id": i} for i in ids]})
    payload = generation_payload(prompt, "local", False)
    schema = payload["format"]
    assert set(schema["required"]) == {"summary", "requirements", "implementation_steps", "test_cases", "risks", "candidate_ids"}
    assert schema["additionalProperties"] is False
    assert schema["properties"]["candidate_ids"]["items"]["enum"] == ids
    assert payload["options"]["temperature"] == 0


def test_correction_schema_preserves_exact_acceptance_cases():
    artifact = {"operations": ["casefold"], "cases": [{"input": " A ", "expected": "A"}, {"input": "  বাংলা  ", "expected": "বাংলা"}]}
    prompt = CORRECTION_PREFIX + " DATA: " + json.dumps(artifact)
    schema = generation_payload(prompt, "local", False)["format"]
    assert schema["properties"]["cases"]["const"] == artifact["cases"]
    assert set(schema["properties"]["operations"]["items"]["enum"]) == {"strip", "casefold", "normalize_nfc", "collapse_whitespace"}
    assert schema["additionalProperties"] is False


@pytest.mark.parametrize("data", [{}, {"candidates": []}, {"candidates": [{"candidate_id": "invented"}]}])
def test_invalid_evidence_fails_closed(data):
    with pytest.raises(ValueError):
        generation_payload(PROPOSAL_PREFIX + " DATA: " + json.dumps(data), "local", False)


def test_ordinary_and_diagnostic_generation_unchanged():
    assert generation_payload("Ordinary question", "local", True) == {"model": "local", "prompt": "Ordinary question", "stream": True}
    diagnostic = generation_payload("If a read-only system diagnostic is needed, return a diagnostic proposal", "local", False)
    assert diagnostic["format"]["properties"]["capability"]["enum"] == ["diagnostics"]


def test_short_repairs_are_measured_and_case_sensitive():
    from private_ai.models.skill_output_schema import passing_short_repairs
    from private_ai.learning.skill_test_runner import run_tests
    artifact = {"operations": ["casefold"], "cases": [
        {"input": " A  B ", "expected": "A  B"},
        {"input": "  বাংলা  ", "expected": "বাংলা"},
    ]}
    before = json.dumps(artifact, sort_keys=True)
    assert passing_short_repairs(artifact) == [["strip"]]
    prompt = CORRECTION_PREFIX + " DATA: " + json.dumps(artifact)
    schema = generation_payload(prompt, "local", False)["format"]
    assert schema["properties"]["operations"]["enum"] == [["strip"]]
    assert run_tests({"operations": ["strip"], "cases": artifact["cases"]})["status"] == "passed"
    assert json.dumps(artifact, sort_keys=True) == before


def test_short_repair_requires_composition():
    from private_ai.models.skill_output_schema import passing_short_repairs
    from private_ai.learning.skill_test_runner import run_tests
    artifact = {"operations": ["strip"], "cases": [{"input": " A  B ", "expected": "a  b"}]}
    candidates = passing_short_repairs(artifact)
    assert candidates
    assert all(len(ops) == 2 for ops in candidates)
    assert all(run_tests({"operations": ops, "cases": artifact["cases"]})["status"] == "passed" for ops in candidates)


def test_unsatisfiable_short_search_retains_restricted_schema():
    from private_ai.models.skill_output_schema import passing_short_repairs
    artifact = {"operations": ["strip"], "cases": [{"input": "a", "expected": "unrelated"}]}
    assert passing_short_repairs(artifact) == []
    prompt = CORRECTION_PREFIX + " DATA: " + json.dumps(artifact)
    operations = generation_payload(prompt, "local", False)["format"]["properties"]["operations"]
    assert "enum" not in operations
    assert operations["maxItems"] == 8

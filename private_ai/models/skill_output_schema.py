"""Constrain local model output for inert skill designs and corrections.

Schemas guide generation only. Existing validators remain the authority.
"""
import json
import re

PROPOSAL_PREFIX = "Prepare an inert skill design proposal, not runnable code."
CORRECTION_PREFIX = "Suggest only a JSON object containing operations and cases for a bounded_text_v1 correction."


def _text(limit):
    return {"type": "string", "minLength": 1, "maxLength": limit}


def _array(items, maximum=20):
    return {"type": "array", "items": items, "minItems": 1, "maxItems": maximum}


def _object(properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


def skill_output_schema(prompt):
    """Return a schema and token budget for the two existing skill prompt contracts."""
    if not prompt.startswith((PROPOSAL_PREFIX, CORRECTION_PREFIX)):
        return None
    _, separator, raw = prompt.partition(" DATA: ")
    if not separator or len(raw) > 100000:
        raise ValueError("Invalid skill generation data")
    data = json.loads(raw)
    if prompt.startswith(PROPOSAL_PREFIX):
        candidates = data.get("candidates") if isinstance(data, dict) else None
        if not isinstance(candidates, list) or not 1 <= len(candidates) <= 60:
            raise ValueError("Invalid proposal evidence")
        ids = [c.get("candidate_id") if isinstance(c, dict) else None for c in candidates]
        if any(not isinstance(i, str) or not re.fullmatch(r"[0-9a-f]{64}", i) for i in ids) or len(set(ids)) != len(ids):
            raise ValueError("Invalid evidence identifiers")
        return _object({"summary": _text(2000), "requirements": _array(_text(1000)),
                        "implementation_steps": _array(_text(2000)), "test_cases": _array(_text(2000)),
                        "risks": _array(_text(1000)), "candidate_ids": _array({"type": "string", "enum": ids}, min(20, len(ids)))}), 2048
    from private_ai.learning.skill_test_runner import validate_artifact, OPERATIONS, MAX_OPERATIONS
    artifact = validate_artifact(data)
    operations = _array({"type": "string", "enum": sorted(OPERATIONS)}, MAX_OPERATIONS)
    candidates = passing_short_repairs(artifact)
    if candidates:
        # Hybrid repair: the model selects a tested short sequence. It still
        # generates the candidate; the independent correction evaluator retests it.
        operations["enum"] = candidates
    return _object({"operations": operations,
                    "cases": {"const": artifact["cases"]}}), 4096


def passing_short_repairs(artifact):
    """Find shortest passing sequences up to depth three (at most 84 trials).

    This is limited to the existing trusted text interpreter and supplied cases.
    No match leaves the ordinary restricted model schema available.
    Passing cases never establish general correctness or execution authority.
    """
    from itertools import product
    from private_ai.learning.skill_test_runner import validate_artifact, OPERATIONS, run_tests
    artifact = validate_artifact(artifact)
    for length in range(1, 4):
        candidates = []
        for sequence in product(sorted(OPERATIONS), repeat=length):
            candidate = {"operations": list(sequence), "cases": artifact["cases"]}
            if run_tests(candidate)["status"] == "passed":
                candidates.append(candidate["operations"])
        if candidates:
            return candidates
    return []

"""Evaluate correction candidates without installing or approving them."""
import json
from .skill_test_runner import validate_artifact, run_tests

def evaluate_correction(original, candidate_json):
    original = validate_artifact(original)
    if not isinstance(candidate_json, str) or len(candidate_json)>20000:
        raise ValueError("Invalid correction candidate")
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:
                raise ValueError("Duplicate correction field")
            result[key]=value
        return result
    try:
        decoded=json.loads(candidate_json,object_pairs_hook=unique)
    except RecursionError as exc:
        raise ValueError("Correction JSON nesting too deep") from exc
    candidate=validate_artifact(decoded)
    if candidate["cases"] != original["cases"]:
        raise ValueError("Correction cannot replace acceptance cases")
    return {"artifact":candidate,"report":run_tests(candidate),
            "approval_required":True,"installation_allowed":False}

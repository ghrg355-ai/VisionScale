"""Verify deterministic outcomes; elapsed time is an observation, not authority."""
from .skill_test_runner import run_tests

def verify_report(artifact,report):
    if not isinstance(report,dict):
        raise ValueError("Invalid test report")
    reproduced=run_tests(artifact)
    expected_keys=set(reproduced)|{"proposal_id","proposal_sha256","artifact_sha256"}
    if set(report)!=expected_keys:
        raise ValueError("Unexpected test report fields")
    elapsed=report["elapsed_ns"]
    if type(elapsed) is not int or elapsed<0:
        raise ValueError("Invalid test duration")
    # Compare JSON encodings to distinguish bool from int in nested results.
    import json
    for key,value in reproduced.items():
        if key!="elapsed_ns" and json.dumps(report[key],sort_keys=True)!=json.dumps(value,sort_keys=True):
            raise ValueError("Test outcomes cannot be reproduced")
    return True

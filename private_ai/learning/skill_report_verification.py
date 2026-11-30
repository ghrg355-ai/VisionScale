"""Verify deterministic outcomes; elapsed time is an observation, not authority."""
from .skill_test_runner import run_tests

def _matches_expected(actual,expected):
    """Traverse only the bounded, trusted report shape; require exact JSON types."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected,dict):
        return actual.keys()==expected.keys() and all(
            _matches_expected(actual[key],value) for key,value in expected.items())
    if isinstance(expected,list):
        return len(actual)==len(expected) and all(
            _matches_expected(a,b) for a,b in zip(actual,expected))
    return actual==expected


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
    # Require exact types (e.g. bool is not int) without serializing untrusted trees.
    for key,value in reproduced.items():
        if key!="elapsed_ns" and not _matches_expected(report[key],value):
            raise ValueError("Test outcomes cannot be reproduced")
    return True

import pytest
from private_ai.learning.skill_test_runner import run_tests
from private_ai.learning.skill_report_verification import verify_report

ARTIFACT={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}

def report_for(artifact=ARTIFACT):
    return dict(run_tests(artifact),proposal_id="p",proposal_sha256="a"*64,artifact_sha256="b"*64)

@pytest.mark.parametrize("expected",["a","b"])
def test_real_outcomes(expected):
    artifact={"operations":["strip"],"cases":[{"input":" a ","expected":expected}]}
    assert verify_report(artifact,report_for(artifact)) is True

def test_timing_is_not_authority():
    report=report_for()
    report["elapsed_ns"]=0
    assert verify_report(ARTIFACT,report) is True

@pytest.mark.parametrize("key,value",[("status","failed"),("functional_cases",[{"case":1,"passed":1}]),("boundary_checks",[]),("installation_allowed",True),("proposal_requirements_verified",True),("elapsed_ns",True),("elapsed_ns",-1),("runner","unknown"),("extra",True)])
def test_report_tampering(key,value):
    report=report_for()
    report[key]=value
    with pytest.raises(ValueError):
        verify_report(ARTIFACT,report)

def test_forged_pass():
    artifact={"operations":["strip"],"cases":[{"input":" a ","expected":"wrong"}]}
    with pytest.raises(ValueError):
        verify_report(artifact,report_for())

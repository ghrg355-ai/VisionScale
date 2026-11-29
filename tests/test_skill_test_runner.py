import pytest
from private_ai.learning.skill_test_runner import run_tests,transform

def test_unicode_pipeline():
    report=run_tests({"operations":["strip","normalize_nfc","casefold","collapse_whitespace"],
                      "cases":[{"input":"  Cafe\u0301   Straße  ","expected":"café strasse"}]})
    assert report["status"]=="passed"
    assert all(c["passed"] for c in report["boundary_checks"])
    assert report["installation_allowed"] is False
    assert report["proposal_requirements_verified"] is False

def test_failed_expected_output():
    report=run_tests({"operations":["strip"],"cases":[{"input":" a ","expected":"b"}]})
    assert report["status"]=="failed"
    assert report["functional_cases"]==[{"case":1,"passed":False}]

@pytest.mark.parametrize("artifact",[
    {"operations":["exec"],"cases":[{"input":"a","expected":"a"}]},
    {"operations":[{}],"cases":[{"input":"a","expected":"a"}]},
    {"operations":["strip"]*9,"cases":[{"input":"a","expected":"a"}]},
    {"operations":["strip"],"cases":[]},
    {"operations":["strip"],"cases":[{"input":"a"*4097,"expected":"a"}]},
    {"operations":["strip"],"cases":[{"input":"a","expected":"a"*16385}]},
    {"operations":["strip"],"cases":[{"input":"a","expected":"a"}],"code":"print(1)"},
])
def test_invalid_artifact(artifact):
    with pytest.raises(ValueError):
        run_tests(artifact)

def test_literal_code_remains_data():
    assert transform(["strip"]," __import__('os') ")=="__import__('os')"

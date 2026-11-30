import json
import pytest
from private_ai.learning.skill_correction import evaluate_correction

def test_correction_preserves_cases():
    original={"operations":["casefold"],"cases":[{"input":" A ","expected":"a"}]}
    candidate=dict(original,operations=["strip","casefold"])
    result=evaluate_correction(original,json.dumps(candidate))
    assert result["report"]["status"]=="passed"
    assert result["installation_allowed"] is False
    assert result["approval_required"] is True
    with pytest.raises(ValueError):
        evaluate_correction(original,json.dumps(dict(candidate,cases=[{"input":"a","expected":"a"}])))
    with pytest.raises(ValueError):
        evaluate_correction(original,json.dumps(dict(candidate,operations=["exec"])))


def test_deeply_nested_model_json_rejected():
    original={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}
    with pytest.raises(ValueError):
        evaluate_correction(original,"["*5000+"0"+"]"*5000)


def test_decoder_recursion_error_translated(monkeypatch):
    original={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}
    def recurse(*args,**kwargs):
        raise RecursionError("decoder recursion")
    monkeypatch.setattr(json,"loads",recurse)
    with pytest.raises(ValueError,match="nesting too deep"):
        evaluate_correction(original,"[]")

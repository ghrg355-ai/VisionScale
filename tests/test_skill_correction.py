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

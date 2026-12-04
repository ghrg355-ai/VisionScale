import json
import pytest
from private_ai.learning.master_assessment import assessment_cases, assess_answers


def correct(skill):
    return [json.dumps(c["expected"]) for c in assessment_cases(skill)]


@pytest.mark.parametrize("skill", ["AI-452", "AI-455"])
@pytest.mark.parametrize("personality", ["male", "female"])
def test_fixed_cases(skill, personality):
    result = assess_answers(personality, skill, correct(skill))
    assert result["assessment_passed"]
    assert result["case_outcomes"] == [True, True]
    assert not result["authorship_verified"]
    assert not result["mastery_verified"]
    assert not result["execution_authorized"]
    assert len(result["report_sha256"]) == 64


def test_separate_profiles_and_repeatability():
    answers = correct("AI-455")
    male = assess_answers("male", "AI-455", answers)
    assert male == assess_answers("male", "AI-455", answers)
    assert male["report_sha256"] != assess_answers("female", "AI-455", answers)["report_sha256"]


def test_wrong_answer_and_exact_types():
    result = assess_answers("male", "AI-455", ['[{"index":3,"first_index":true},{"index":5,"first_index":2}]', '[]'])
    assert result["case_outcomes"] == [False, True]
    assert not result["assessment_passed"]


@pytest.mark.parametrize("answers", [[], [1, 2], ["x", "[]"], ["NaN", "[]"], ['{"a":1,"a":2}', "[]"], [" "*8193, "[]"], ["["*2000+"]"*2000, "[]"]])
def test_bad_answers(answers):
    with pytest.raises(ValueError):
        assess_answers("male", "AI-455", answers)


@pytest.mark.parametrize("personality,skill", [("admin", "AI-455"), ("male", "AI-999"), (None, "AI-455"), ("female", [])])
def test_bad_identity(personality, skill):
    with pytest.raises(ValueError):
        assess_answers(personality, skill, ["[]", "[]"])


def test_fresh_cases():
    assessment_cases("AI-455")[0]["expected"].clear()
    assert assessment_cases("AI-455")[0]["expected"]

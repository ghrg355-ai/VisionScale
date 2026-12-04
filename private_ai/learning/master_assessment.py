"""Fixed practical assessments of submitted answers, not proof of AI authorship."""
import hashlib
import json


ASSESSMENT_VERSION = 1


def assessment_cases(skill):
    if skill == "AI-452":
        return [
            {"input": {"title": "Lesson", "passages": ["বাংলা", "  text  "]},
             "expected": [{"title": "Lesson", "index": 1, "text": "বাংলা"},
                          {"title": "Lesson", "index": 2, "text": "  text  "}]},
            {"input": {"title": "One", "passages": ["0"]},
             "expected": [{"title": "One", "index": 1, "text": "0"}]},
        ]
    if skill == "AI-455":
        return [
            {"input": ["বাংলা", "a", "বাংলা", "A", "a"],
             "expected": [{"index": 3, "first_index": 1}, {"index": 5, "first_index": 2}]},
            {"input": ["a", "A", "a "], "expected": []},
        ]
    raise ValueError("Assessment unavailable")


def _canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def assess_answers(personality, skill, answers):
    """Compare JSON text submissions with fixed expected outputs, using exact JSON types."""
    if type(personality) is not str or personality not in ("male", "female"):
        raise ValueError("Unknown personality")
    if type(skill) is not str:
        raise ValueError("Unknown skill")
    cases = assessment_cases(skill)
    if type(answers) is not list or len(answers) != len(cases):
        raise ValueError("Incorrect answer count")
    outcomes = []
    digests = []
    for answer, case in zip(answers, cases):
        if type(answer) is not str or len(answer) > 8192:
            raise ValueError("Invalid answer size or type")
        def unique_pairs(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate answer key")
                result[key] = value
            return result
        try:
            value = json.loads(answer, object_pairs_hook=unique_pairs)
            stack = [(value, 0)]
            while stack:
                item, depth = stack.pop()
                if depth > 16:
                    raise ValueError("Answer nested too deeply")
                children = item.values() if type(item) is dict else item if type(item) is list else ()
                stack.extend((child, depth + 1) for child in children)
            canonical = _canonical(value)
        except (ValueError, RecursionError, OverflowError) as exc:
            raise ValueError("Invalid JSON answer") from exc
        outcomes.append(canonical == _canonical(case["expected"]))
        digests.append(hashlib.sha256(canonical.encode()).hexdigest())
    report = {"version": ASSESSMENT_VERSION, "personality": personality, "skill_id": skill,
              "case_outcomes": outcomes, "answer_sha256": digests,
              "assessment_passed": all(outcomes), "authorship_verified": False,
              "mastery_verified": False, "execution_authorized": False}
    return dict(report, report_sha256=hashlib.sha256(_canonical(report).encode()).hexdigest())

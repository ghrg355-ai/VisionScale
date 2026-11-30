"""Check actual worker parity with the trusted bounded-text interpreter."""
from itertools import product
import sys
import pytest
from private_ai.learning.skill_capabilities import transform_with_policy
from private_ai.learning.skill_process import execute_isolated
from private_ai.learning.skill_test_runner import OPERATIONS

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux resource-limited worker")
OPS = sorted(OPERATIONS)
POLICY = {"operations": OPS, "max_input": 4096, "max_output": 16384}


def artifact(ops):
    return {"operations": list(ops), "cases": [{"input": "", "expected": ""}]}


@pytest.mark.parametrize("ops", [ops for n in range(1, 4) for ops in product(OPS, repeat=n)] + [tuple(OPS) * 2, ("casefold",) * 8])
def test_actual_worker_matches_interpreter(ops):
    value = "\t Cafe\u0301  Straße\nবাংলা  😀\x00  "
    expected = transform_with_policy(artifact(ops), value, POLICY)
    assert execute_isolated(artifact(ops), value, POLICY) == expected


@pytest.mark.parametrize("value,limit", [("ß", 1), ("ﬃ", 2), ("İ", 1)])
def test_expansion_rejected_by_both_paths(value, limit):
    policy = dict(POLICY, max_output=limit)
    for run in (transform_with_policy, execute_isolated):
        with pytest.raises(ValueError, match="Policy output limit exceeded"):
            run(artifact(["casefold"]), value, policy)


@pytest.mark.parametrize("value,limit", [("ß", 2), ("ﬃ", 3), ("İ", 2)])
def test_expansion_at_exact_output_limit(value, limit):
    policy = dict(POLICY, max_output=limit)
    expected = transform_with_policy(artifact(["casefold"]), value, policy)
    assert len(expected) == limit
    assert execute_isolated(artifact(["casefold"]), value, policy) == expected


@pytest.mark.parametrize("run", [transform_with_policy, execute_isolated])
def test_operation_policy_cannot_be_bypassed_with_repetition(run):
    with pytest.raises(ValueError, match="Operation denied by policy"):
        run(artifact(["strip", "casefold", "strip"]), " A ", dict(POLICY, operations=["strip"]))

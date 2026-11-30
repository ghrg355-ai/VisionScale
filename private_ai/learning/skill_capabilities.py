"""Descriptive capability contract; never grants execution authority."""
from .skill_test_runner import RUNNER_ID, OPERATIONS, MAX_INPUT, MAX_OUTPUT, MAX_OPERATIONS, MAX_CASES

def capability_contract():
    return {
        "runner": RUNNER_ID,
        "operations": sorted(OPERATIONS),
        "limits": {"input_characters": MAX_INPUT, "output_characters": MAX_OUTPUT,
                   "operations": MAX_OPERATIONS, "test_cases": MAX_CASES},
        "permissions": {"filesystem": False, "network": False, "subprocess": False,
                        "arbitrary_code": False, "package_installation": False},
        "admin_approval_required": True,
        "execution_authorized": False,
    }

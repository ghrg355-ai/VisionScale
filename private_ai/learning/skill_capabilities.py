"""Descriptive capability contract; never grants execution authority."""
from .skill_catalog import target_catalog
from .master_skill_catalog import master_catalog_summary
from .skill_test_runner import RUNNER_ID, OPERATIONS, MAX_INPUT, MAX_OUTPUT, MAX_OPERATIONS, MAX_CASES

def capability_contract():
    return {
        "runner": RUNNER_ID,
        "target_catalog": target_catalog(),
        "master_catalog": master_catalog_summary(),
        "operations": sorted(OPERATIONS),
        "limits": {"input_characters": MAX_INPUT, "output_characters": MAX_OUTPUT,
                   "operations": MAX_OPERATIONS, "test_cases": MAX_CASES},
        "permissions": {"filesystem": False, "network": False, "subprocess": False,
                        "arbitrary_code": False, "package_installation": False},
        "admin_approval_required": True,
        "execution_authorized": False,
    }


def authorize_artifact_scope(approval, artifact):
    """Accept only the supported runner scope and its exact declarative operations.

    This is a deny-by-default capability gate, not a general-purpose sandbox.
    The caller must still verify the owner, approval and artifact digest.
    """
    from .skill_test_runner import validate_artifact
    if not isinstance(approval,dict) or approval.get("scope")!=RUNNER_ID:
        raise ValueError("Unsupported approval capability scope")
    return validate_artifact(artifact)


def validate_restrictions(policy):
    """A restrictive policy cannot expand the built-in execution capabilities."""
    if not isinstance(policy,dict) or set(policy)!={"operations","max_input","max_output"}:
        raise ValueError("Invalid restriction policy")
    ops=policy["operations"]
    if not isinstance(ops,list) or not ops or any(not isinstance(op,str) or op not in OPERATIONS for op in ops) or len(set(ops))!=len(ops):
        raise ValueError("Invalid operation restrictions")
    for key,maximum in (("max_input",MAX_INPUT),("max_output",MAX_OUTPUT)):
        if type(policy[key]) is not int or not 1<=policy[key]<=maximum:
            raise ValueError("Invalid resource restriction")
    return {"operations":sorted(ops),"max_input":policy["max_input"],"max_output":policy["max_output"]}


def check_artifact_restrictions(artifact,policy):
    from .skill_test_runner import validate_artifact
    artifact=validate_artifact(artifact)
    policy=validate_restrictions(policy)
    if not set(artifact["operations"]).issubset(policy["operations"]):
        raise ValueError("Operation denied by policy")
    return artifact,policy


def transform_with_policy(artifact,value,policy):
    """Caller must already have checked exact approval and artifact binding."""
    from .skill_test_runner import transform
    artifact,policy=check_artifact_restrictions(artifact,policy)
    if not isinstance(value,str) or len(value)>policy["max_input"]:
        raise ValueError("Policy input limit exceeded")
    result=transform(artifact["operations"],value)
    if len(result)>policy["max_output"]:
        raise ValueError("Policy output limit exceeded")
    return result


def restricted_transform(approval,artifact,value,policy):
    """Scope validation does not substitute for current owner approval."""
    return transform_with_policy(authorize_artifact_scope(approval,artifact),value,policy)

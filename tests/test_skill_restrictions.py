import pytest
from private_ai.learning.skill_capabilities import validate_restrictions,restricted_transform
from private_ai.learning.skill_test_runner import MAX_INPUT

APPROVAL={"scope":"bounded_text_v1"}
ARTIFACT={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}
POLICY={"operations":["strip"],"max_input":10,"max_output":2}

def test_restricted_execution():
    assert restricted_transform(APPROVAL,ARTIFACT," a ",POLICY)=="a"
    for value,policy in [("a"*11,POLICY),("abc",POLICY),(" a ",dict(POLICY,operations=["casefold"]))]:
        with pytest.raises(ValueError):
            restricted_transform(APPROVAL,ARTIFACT,value,policy)

@pytest.mark.parametrize("policy",[dict(POLICY,max_input=MAX_INPUT+1),dict(POLICY,max_input=True),dict(POLICY,operations=["exec"]),dict(POLICY,network=True)])
def test_policy_cannot_expand_authority(policy):
    with pytest.raises(ValueError):
        validate_restrictions(policy)

from private_ai.learning.skill_capabilities import capability_contract
from private_ai.learning.skill_test_runner import run_tests, transform
import pytest

def test_contract_matches_runner():
    c=capability_contract()
    assert c["runner"]==run_tests({"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]})["runner"]
    for op in c["operations"]:
        assert isinstance(transform([op]," a "),str)
    with pytest.raises(ValueError):
        transform(["strip"]*(c["limits"]["operations"]+1),"a")

def test_contract_never_grants_authority():
    c=capability_contract()
    assert all(v is False for v in c["permissions"].values())
    assert c["admin_approval_required"] is True
    assert c["execution_authorized"] is False
    c["permissions"]["network"]=True
    assert capability_contract()["permissions"]["network"] is False


def test_target_catalog_is_not_execution_authority():
    contract = capability_contract()
    assert contract["target_catalog"]["target_entry_count"] == 400
    assert contract["target_catalog"]["execution_authorized"] is False
    assert contract["execution_authorized"] is False
    assert contract["runner"] == "bounded_text_v1"

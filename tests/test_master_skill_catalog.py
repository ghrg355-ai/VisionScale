import pytest

from private_ai.learning import master_skill_catalog as master
from private_ai.learning.skill_capabilities import capability_contract
from private_ai.learning.skill_test_runner import transform, run_tests


def test_actual_master_file():
    catalog = master.load_master_catalog()
    assert catalog["target_entry_count"] == 1000
    assert catalog["department_count"] == 45
    assert [entry["id"] for entry in catalog["entries"]] == [
        f"AI-{i:03d}" for i in range(1, 1001)]
    assert sum(e["target_level"] is not None for e in catalog["entries"]) == 575
    assert all(e["status"] == "planned" and not e["execution_authorized"]
               for e in catalog["entries"])
    assert not catalog["execution_authorized"]
    assert not catalog["runtime_acceptance_verified"]


def test_contract_preserves_existing_catalogue_and_authority():
    contract = capability_contract()
    assert contract["target_catalog"]["target_entry_count"] == 400
    assert contract["master_catalog"]["target_entry_count"] == 1000
    assert contract["master_catalog"]["execution_authorized"] is False
    assert contract["execution_authorized"] is False
    assert contract["runner"] == "bounded_text_v1"


@pytest.mark.parametrize("old,new", [
    ("| AI-002 |", "| AI-001 |"),
    ("| AI-426 |", "| AI-4260 |"),
    ("| AI-426 | Identify task intent | L01 |", "| AI-426 | Identify task intent | L99 |"),
    ("## 45.", "## 46."),
])
def test_malformed_catalogue_rejected(old, new):
    original = master.CATALOG_PATH.read_text(encoding="utf-8")
    assert old in original
    with pytest.raises(ValueError):
        master.parse_master_catalog(original.replace(old, new, 1))


def test_missing_catalogue_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setattr(master, "CATALOG_PATH", tmp_path / "missing.md")
    result = master.master_catalog_summary()
    assert result == {"status": "unavailable", "execution_authorized": False,
                      "runtime_acceptance_verified": False}


def test_catalogue_mutation_is_not_persistent():
    catalog = master.load_master_catalog()
    catalog["entries"][0]["execution_authorized"] = True
    assert not master.load_master_catalog()["entries"][0]["execution_authorized"]


def test_ai_481_unicode_normalisation_existing_runner_nfc_scope():
    assert transform(["normalize_nfc"], "Cafe\u0301") == "Café"
    assert transform(["normalize_nfc"], "\u09a1\u09bc") == "\u09a1\u09bc"
    report = run_tests({"operations": ["normalize_nfc"], "cases": [
        {"input": "Cafe\u0301", "expected": "Café"},
        {"input": "বাংলা", "expected": "বাংলা"}]})
    assert report["status"] == "passed"
    assert not report["installation_allowed"]
    assert not report["proposal_requirements_verified"]
    with pytest.raises(ValueError):
        transform(["arbitrary_code"], "test")

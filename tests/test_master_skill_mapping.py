import pytest
from private_ai.learning.master_skill_mapping import attach_document_titles, skill_mapping


def test_titles_preserve_unicode_and_order():
    passages = ["বাংলা", "  literal <script>  "]
    result = attach_document_titles("Lesson 1", passages)
    assert result == [{"title": "Lesson 1", "index": i, "text": p}
                      for i, p in enumerate(passages, 1)]
    assert passages == ["বাংলা", "  literal <script>  "]


@pytest.mark.parametrize("title,passages", [
    ("", ["a"]), ("x" * 513, ["a"]), ("x", []), ("x", ["a"] * 101),
    ("x", ["a" * 4097]), ("x", [None]), ("x", "a"), ("x", [" "]),
])
def test_invalid_input(title, passages):
    with pytest.raises(ValueError):
        attach_document_titles(title, passages)


def fixture_entries():
    entries = [{"id": f"AI-{i:03d}", "name": f"Skill {i}"} for i in range(1, 1001)]
    entries[451]["name"] = "Attach document titles to chunks"
    entries[454]["name"] = "Detect duplicate knowledge passages"
    entries[850]["name"] = "Import CSV records"
    entries[851]["name"] = "Inspect missing values"
    entries[480]["name"] = "Normalise Unicode text"
    return entries


def test_mapping_is_inert_and_complete():
    result = skill_mapping(fixture_entries())
    assert len(result) == 1000
    assert sum(x["status"] == "unmapped" for x in result) == 995
    assert all(not x["execution_authorized"] for x in result)
    assert result[451]["status"] == "candidate_helper"
    assert result[454]["status"] == "candidate_helper"
    assert result[850]["status"] == "candidate_helper"
    assert result[851]["status"] == "candidate_helper"
    assert result[480]["status"] == "partial_existing"


def test_mapping_rejects_drift():
    entries = fixture_entries()
    entries[451]["name"] = "Different skill"
    with pytest.raises(ValueError):
        skill_mapping(entries)

import pytest
from private_ai.learning.master_basic_skills import duplicate_passages, inspect_missing_values


def test_duplicate_indices_and_original_preservation():
    data = ["বাংলা", "a", "বাংলা", "A", "a", "a "]
    assert duplicate_passages(data) == [{"index": 3, "first_index": 1},
                                        {"index": 5, "first_index": 2}]
    assert data == ["বাংলা", "a", "বাংলা", "A", "a", "a "]


@pytest.mark.parametrize("data", [[], [" "], [None], "a", ["a"] * 101, ["a" * 4097]])
def test_duplicate_invalid(data):
    with pytest.raises(ValueError):
        duplicate_passages(data)


def test_missing_distinguishes_false_and_zero():
    rows = [{"a": 0, "b": False}, {"a": None, "b": " "}, {"b": "বাংলা"}, {}]
    assert inspect_missing_values(["a", "b"], rows) == {
        "row_count": 4, "columns": {"a": {"absent": 2, "null": 1, "blank": 0},
                                    "b": {"absent": 1, "null": 0, "blank": 1}}}
    assert rows[0] == {"a": 0, "b": False}


@pytest.mark.parametrize("columns,rows", [
    ([], [{}]), (["a", "a"], [{}]), (["a"], []), (["a"], [{"b": 1}]),
    (["a"], [{"a": []}]), (["a"], [{"a": float("nan")}]),
    (["a"], [{"a": float("inf")}]), (["a"], [{"a": "a" * 4097}]),
    (["a"], [{}] * 101), ([" "] , [{}]),
])
def test_missing_invalid(columns, rows):
    with pytest.raises(ValueError):
        inspect_missing_values(columns, rows)

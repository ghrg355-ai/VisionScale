from private_ai.learning.skill_catalog import target_catalog


def test_inventory_counts_and_stable_ids():
    catalog = target_catalog()
    departments = catalog["departments"]
    assert catalog["department_count"] == len(departments) == 40
    assert catalog["target_entry_count"] == 400
    ids = []
    for i, department in enumerate(departments, 1):
        assert department["id"] == f"D{i:02d}"
        assert len(department["skills"]) == 10
        for j, skill in enumerate(department["skills"], 1):
            assert skill["id"] == f"D{i:02d}-S{j:02d}"
            assert skill["name"].strip()
            ids.append(skill["id"])
    assert len(set(ids)) == 400


def test_no_authority_or_runtime_claim():
    catalog = target_catalog()
    assert catalog["execution_authorized"] is False
    assert catalog["runtime_acceptance_verified"] is False
    for department in catalog["departments"]:
        for skill in department["skills"]:
            assert skill["status"] == "planned"
            assert skill["execution_authorized"] is False


def test_mutation_cannot_change_catalog():
    catalog = target_catalog()
    catalog["departments"][0]["skills"][0]["execution_authorized"] = True
    catalog["departments"].clear()
    fresh = target_catalog()
    assert len(fresh["departments"]) == 40
    assert fresh["departments"][0]["skills"][0]["execution_authorized"] is False


def test_teaching_and_all_age_requirements_present():
    departments = target_catalog()["departments"]
    assert departments[34]["name"] == "Teaching intelligence"
    assert departments[35]["name"] == "Age-adaptive education"
    assert "Universal all-age education" in {s["name"] for s in departments[35]["skills"]}
    assert departments[36]["name"] == "Educational development"

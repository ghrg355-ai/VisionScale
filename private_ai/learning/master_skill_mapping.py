"""Descriptive skill mappings and bounded pure helpers; not an execution gateway."""


def attach_document_titles(title, passages):
    """AI-452: attach caller-supplied titles without changing passage text."""
    if not isinstance(title, str) or not title.strip() or len(title) > 512:
        raise ValueError("Invalid document title")
    if not isinstance(passages, list) or not 1 <= len(passages) <= 100:
        raise ValueError("Invalid passage count")
    if any(not isinstance(p, str) or not p.strip() or len(p) > 4096 for p in passages):
        raise ValueError("Invalid passage")
    return [{"title": title, "index": i, "text": p} for i, p in enumerate(passages, 1)]


def skill_mapping(entries):
    """Classify every entry without granting authority or inferring similar names."""
    known = {
        "AI-452": ("Attach document titles to chunks", "attach_document_titles", "candidate_helper"),
        "AI-455": ("Detect duplicate knowledge passages", "master_basic_skills:duplicate_passages", "candidate_helper"),
        "AI-851": ("Import CSV records", "master_csv_skill:import_csv_records", "candidate_helper"),
        "AI-852": ("Inspect missing values", "master_basic_skills:inspect_missing_values", "candidate_helper"),
        "AI-481": ("Normalise Unicode text", "bounded_text_v1:normalize_nfc", "partial_existing"),
    }
    if len(entries) != 1000:
        raise ValueError("Unexpected catalogue size")
    result = []
    for index, entry in enumerate(entries, 1):
        identifier = f"AI-{index:03d}"
        if entry["id"] != identifier:
            raise ValueError("Unexpected skill identifier")
        name, implementation, status = known.get(identifier, (entry["name"], None, "unmapped"))
        if entry["name"] != name:
            raise ValueError("Skill mapping name mismatch")
        result.append({"id": identifier, "implementation": implementation,
                       "status": status, "execution_authorized": False})
    return result

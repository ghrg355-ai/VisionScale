"""Read-only master skill catalogue. Never installs code or grants permissions."""
import re
from pathlib import Path

CATALOG_PATH = Path(__file__).resolve().parents[2] / "SKILL.md"
MAX_BYTES = 512 * 1024
EXPECTED_COUNT = 1000
EXPECTED_DEPARTMENTS = 45
_DEPARTMENT = re.compile(r"^## (\d+)\. (.+)$")
_SKILL = re.compile(r"^\| AI-(\d{3,4}) \|")
_LINK = re.compile(r"\[[^\]\n]+\]\((https://[^\s()]+)\)")
_LEVELS = frozenset(f"L{i:02d}" for i in range(1, 9))


def parse_master_catalog(text):
    """Validate the pinned catalogue format, returning fresh inert records."""
    if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Invalid catalogue size")
    departments = []
    entries = []
    names = set()
    for line in text.splitlines():
        heading = _DEPARTMENT.fullmatch(line)
        if heading:
            number = int(heading.group(1))
            if number != len(departments) + 1:
                raise ValueError("Invalid department sequence")
            departments.append({"number": number, "name": heading.group(2)})
        if not line.startswith("| AI-"):
            continue
        match = _SKILL.match(line)
        columns = [value.strip() for value in line.strip("|").split("|")]
        if not match or not departments or len(columns) not in (3, 4):
            raise ValueError("Invalid skill row")
        number = int(match.group(1))
        if number != len(entries) + 1 or columns[0] != f"AI-{number:03d}":
            raise ValueError("Invalid skill sequence")
        name = columns[1]
        if not name or name.casefold() in names:
            raise ValueError("Invalid or duplicate skill name")
        names.add(name.casefold())
        level = columns[2] if len(columns) == 4 else None
        if (number <= 425 and level is not None) or (number > 425 and level not in _LEVELS):
            raise ValueError("Invalid target level")
        references = columns[-1]
        sources = _LINK.findall(references)
        if not sources and references != "Custom VisionScale implementation (not an external source)":
            raise ValueError("Missing candidate source")
        entries.append({"id": columns[0], "name": name,
                        "department": departments[-1]["number"], "target_level": level,
                        "candidate_sources": sources, "source_notes": references,
                        "status": "planned", "execution_authorized": False})
    if len(entries) != EXPECTED_COUNT or len(departments) != EXPECTED_DEPARTMENTS:
        raise ValueError("Unexpected master catalogue counts")
    if {entry["department"] for entry in entries} != set(range(1, EXPECTED_DEPARTMENTS + 1)):
        raise ValueError("Empty department")
    return {"schema_version": 1, "department_count": len(departments),
            "target_entry_count": len(entries), "departments": departments,
            "entries": entries, "execution_authorized": False,
            "runtime_acceptance_verified": False}


def load_master_catalog():
    with CATALOG_PATH.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Catalogue too large")
    return parse_master_catalog(raw.decode("utf-8"))


def master_catalog_summary():
    """Unavailable or malformed documentation cannot alter execution authority."""
    try:
        catalog = load_master_catalog()
    except (OSError, ValueError):
        return {"status": "unavailable", "execution_authorized": False,
                "runtime_acceptance_verified": False}
    return {"status": "catalogue_validated",
            "target_entry_count": catalog["target_entry_count"],
            "department_count": catalog["department_count"],
            "level_classified_count": sum(e["target_level"] is not None for e in catalog["entries"]),
            "execution_authorized": False, "runtime_acceptance_verified": False}

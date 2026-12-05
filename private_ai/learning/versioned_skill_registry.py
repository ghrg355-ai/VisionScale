"""Versioned extension catalogue. Records describe skills; they confer no authority."""
import hashlib
import json
import re
from pathlib import Path

DIRECTORY = Path(__file__).with_name("manifests")
FIELDS = {"schema_version", "id", "revision", "concept", "title", "mode",
          "runtime_key", "legacy_refs", "execution_authorized"}
EXTENSION = re.compile(r"AI-([1-9][0-9]{3,8})")
LEGACY = re.compile(r"AI-(?:[0-9]{3}|1000)")
SLUG = re.compile(r"[a-z][a-z0-9-]{2,69}")


def validate(item):
    if type(item) is not dict or item.keys() != FIELDS:
        raise ValueError("Unknown or missing manifest fields")
    if type(item["schema_version"]) is not int or item["schema_version"] != 1:
        raise ValueError("Unsupported manifest schema")
    sid = item["id"]
    if not isinstance(sid, str) or not EXTENSION.fullmatch(sid) or int(sid[3:]) <= 1000:
        raise ValueError("Expected an extension skill ID")
    if type(item["revision"]) is not int or not 1 <= item["revision"] <= 999999:
        raise ValueError("Invalid manifest revision")
    concept, title = item["concept"], item["title"]
    if not isinstance(concept, str) or not SLUG.fullmatch(concept):
        raise ValueError("Invalid concept")
    if not isinstance(title, str) or not 1 <= len(title) <= 80 or title != title.strip() or not title.isprintable():
        raise ValueError("Invalid title")
    key, mode = item["runtime_key"], item["mode"]
    if mode not in ("candidate", "advisory") or item["execution_authorized"] is not False:
        raise ValueError("Execution grants are not manifest fields")
    if (mode == "candidate" and key is not None) or (mode == "advisory" and
            (not isinstance(key, str) or not SLUG.fullmatch(key))):
        raise ValueError("Invalid advisory mapping")
    refs = item["legacy_refs"]
    if type(refs) is not list or len(refs) > 15 or any(
            not isinstance(r, str) or not LEGACY.fullmatch(r) or r == "AI-000" for r in refs
    ) or len(set(refs)) != len(refs):
        raise ValueError("Invalid legacy references")
    return item


def _unique_pairs(pairs):
    item = {}
    for key, value in pairs:
        if key in item:
            raise ValueError("Duplicate JSON field")
        item[key] = value
    return item


def bundled():
    """Read only application-owned JSON. Never scan user packages or remote sources."""
    found = []
    for p in DIRECTORY.glob("*.json"):
        with p.open("rb") as handle:
            data = handle.read(4097)
        if len(data) > 4096:
            raise ValueError("Manifest too large")
        item = validate(json.loads(data, object_pairs_hook=_unique_pairs))
        if p.name != f"{item['id']}-v{item['revision']}.json":
            raise ValueError("Manifest filename does not match identity")
        found.append(item)
    return sorted(found, key=lambda x: (int(x["id"][3:]), x["revision"]))


def register_version(con, item):
    """Append a validated record inside the caller's transaction, or verify it already exists."""
    validate(item)
    manifest = json.dumps(item, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    digest = hashlib.sha256(manifest.encode()).hexdigest()
    old = con.execute(
        "SELECT concept,digest,manifest FROM skill_registry_versions WHERE skill_id=? AND revision=?",
        (item["id"], item["revision"]),
    ).fetchone()
    record = (item["concept"], digest, manifest)
    if old is not None:
        if tuple(old) != record:
            raise ValueError("Registry revision is immutable; append a new version")
        return
    con.execute(
        "INSERT INTO skill_registry_versions(skill_id,revision,concept,digest,manifest) VALUES(?,?,?,?,?)",
        (item["id"], item["revision"], *record),
    )


def sync_bundled(con, advisory):
    """Persist bundled revisions and return display metadata for only known chat skills."""
    mapped = {}
    history = {}
    for item in bundled():
        key = item["runtime_key"]
        identity = item["id"]
        if key is not None and (key not in advisory or mapped.get(key, identity) != identity):
            raise ValueError("Manifest conflicts with bundled advisory skills")
        if key is not None:
            mapped[key] = identity
        register_version(con, item)
        history[identity] = item
    return {
        item["runtime_key"]: {"catalogue_id": item["id"], "manifest_revision": item["revision"]}
        for item in history.values() if item["mode"] == "advisory"
    }

import sqlite3
from pathlib import Path
from contextlib import closing

import pytest

from private_ai.learning.versioned_skill_registry import bundled, register_version, sync_bundled, validate

MIGRATION = Path(__file__).resolve().parents[1] / "database/migrations/018_skill_registry.sql"
KEYS = ("competitor-analysis", "approval-brief", "upload-preflight")


def test_registry_pins_versions_deduplicates_and_excludes_candidates():
    with closing(sqlite3.connect(":memory:")) as con:
        con.executescript(MIGRATION.read_text())
        assert tuple(sync_bundled(con, KEYS)) == KEYS
        assert sync_bundled(con, KEYS)["competitor-analysis"] == {"catalogue_id":"AI-1001","manifest_revision":1}
        v1 = bundled()[0]
        v2 = dict(v1, revision=2, title="Updated title")
        register_version(con, v2)
        assert con.execute("SELECT COUNT(*) FROM skill_registry_versions").fetchone() == (6,)
        with pytest.raises(ValueError, match="immutable"):
            register_version(con, dict(v1, title="Unexpected edit"))
        with pytest.raises(sqlite3.IntegrityError, match="collision"):
            register_version(con, dict(v1, id="AI-12345"))
        with pytest.raises(sqlite3.IntegrityError, match="contiguous"):
            register_version(con, dict(v2, revision=4))
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            con.execute("DELETE FROM skill_registry_versions")
        assert sync_bundled(con, KEYS)["competitor-analysis"]["manifest_revision"] == 1


@pytest.mark.parametrize("changes", [
    {"execution_authorized":True}, {"run":"shell"}, {"schema_version":True},
    {"id":"AI-099"}, {"id":"AI-1000"}, {"revision":True},
    {"mode":"candidate"}, {"runtime_key":None}, {"runtime_key":"https://example.invalid"},
    {"legacy_refs":["AI-000"]}, {"legacy_refs":["AI-033","AI-033"]},
])
def test_invalid_manifest_cannot_be_registered(changes):
    with pytest.raises(ValueError):
        validate(dict(bundled()[0], **changes))


def test_future_ids_and_untrusted_runtime_mapping():
    assert validate(dict(bundled()[0], id="AI-10001"))["id"] == "AI-10001"
    with closing(sqlite3.connect(":memory:")) as con, pytest.raises(ValueError,match="bundled advisory"):
        con.executescript(MIGRATION.read_text())
        sync_bundled(con, ())

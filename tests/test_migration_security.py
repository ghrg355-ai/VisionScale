"""Isolated migration integrity tests; not full application schema replay."""
import sqlite3
import pytest
from database.migration_manager import migrate


@pytest.fixture
def baseline(tmp_path):
    root = tmp_path / 'migrations'
    root.mkdir()
    (root / '001_initial.sql').write_text('CREATE TABLE records(id INTEGER PRIMARY KEY);\n')
    con = sqlite3.connect(':memory:')
    migrate(con, root)
    yield con, root
    con.close()


def test_repeated_and_checksum(baseline):
    con, root = baseline
    migrate(con, root)
    assert con.execute('SELECT count(*) FROM schema_migrations').fetchone() == (1,)
    (root / '001_initial.sql').write_text('CREATE TABLE other(id INTEGER);\n')
    with pytest.raises(RuntimeError, match='checksum'):
        migrate(con, root)
    assert not con.in_transaction


def test_failed_migration_rollback(baseline):
    con, root = baseline
    (root / '002_bad.sql').write_text('CREATE TABLE extra(id INTEGER);\nINSERT INTO missing VALUES (1);\n')
    with pytest.raises(sqlite3.OperationalError):
        migrate(con, root)
    assert con.execute("SELECT name FROM sqlite_master WHERE name='extra'").fetchone() is None
    assert con.execute('SELECT count(*) FROM schema_migrations').fetchone() == (1,)


def test_version_gap(baseline):
    con, root = baseline
    (root / '003_gap.sql').write_text('CREATE TABLE extra(id INTEGER);\n')
    with pytest.raises(RuntimeError, match='Noncontiguous'):
        migrate(con, root)


def test_newer_schema_rejected(baseline):
    con, root = baseline
    (root / '001_initial.sql').unlink()
    with pytest.raises(RuntimeError, match='newer'):
        migrate(con, root)


def test_foreign_key_violation_rolls_back(baseline):
    con, root = baseline
    (root / '002_bad.sql').write_text('CREATE TABLE child(id INTEGER REFERENCES records(id));\nINSERT INTO child VALUES (9);\n')
    with pytest.raises(RuntimeError, match='Foreign key integrity'):
        migrate(con, root)
    assert con.execute("SELECT name FROM sqlite_master WHERE name='child'").fetchone() is None

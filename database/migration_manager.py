"""Transactional, checksummed additive migrations; trusted source files only."""
import hashlib
import sqlite3
from pathlib import Path
ROOT=Path(__file__).parent/"migrations"

def migrate(con, root=ROOT):
    if con.in_transaction:
        raise RuntimeError("Migration requires a clean connection")
    files=sorted(root.glob("*.sql"))
    versions=[int(p.name.split("_",1)[0]) for p in files]
    if versions!=list(range(1,len(files)+1)):
        raise RuntimeError("Noncontiguous migration versions")
    with con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY,name TEXT NOT NULL,checksum TEXT NOT NULL,applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        applied={v:(n,c) for v,n,c in con.execute("SELECT version,name,checksum FROM schema_migrations")}
        if set(applied)-set(versions):
            raise RuntimeError("Database schema is newer than application")
        if sorted(applied)!=list(range(1,len(applied)+1)):
            raise RuntimeError("Applied migration history has gaps")
        for version,path in zip(versions,files):
            raw=path.read_bytes()
            checksum=hashlib.sha256(raw).hexdigest()
            if version in applied:
                if applied[version]!=(path.name,checksum):
                    raise RuntimeError("Applied migration checksum mismatch")
                continue
            statement=""
            for line in raw.decode("utf-8").splitlines(keepends=True):
                statement+=line
                if sqlite3.complete_statement(statement):
                    con.execute(statement)
                    statement=""
            if statement.strip():
                raise RuntimeError("Incomplete migration statement")
            con.execute("INSERT INTO schema_migrations(version,name,checksum) VALUES (?,?,?)",(version,path.name,checksum))
        if con.execute("PRAGMA foreign_key_check").fetchone():
            raise RuntimeError("Foreign key integrity check failed")

import sqlite3
from pathlib import Path
import shutil
from database.migration_manager import migrate

ROOT=Path(__file__).resolve().parents[1]/"database/migrations"

def test_research_migration_upgrade(tmp_path):
    # Isolate research migrations while preserving their exact SQL contents.
    root=tmp_path/"migrations"
    root.mkdir()
    con=sqlite3.connect(":memory:")
    try:
        con.execute("PRAGMA foreign_keys=ON")
        for n in range(1,6):
            (root/f"{n:03d}_baseline.sql").write_text(f"CREATE TABLE baseline_{n}(id INTEGER PRIMARY KEY);\n")
        migrate(con,root)
        for n in range(6,14):
            source=next(ROOT.glob(f"{n:03d}_*.sql"))
            shutil.copyfile(source,root/source.name)
            migrate(con,root)
            assert con.execute("SELECT max(version) FROM schema_migrations").fetchone()[0]==n
        migrate(con,root)
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
        assert con.execute("SELECT count(*) FROM schema_migrations").fetchone()[0]==13
        fresh=sqlite3.connect(":memory:")
        try:
            fresh.execute("PRAGMA foreign_keys=ON")
            migrate(fresh,root)
            query="SELECT type,name,sql FROM sqlite_master ORDER BY type,name"
            assert fresh.execute(query).fetchall()==con.execute(query).fetchall()
        finally:
            fresh.close()
    finally:
        con.close()

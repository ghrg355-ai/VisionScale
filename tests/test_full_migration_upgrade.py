"""Exercise actual migration files against a populated legacy schema fixture."""
import sqlite3
from contextlib import closing
from pathlib import Path
import shutil
import pytest
from database.migration_manager import migrate

ROOT=Path(__file__).resolve().parents[1]/"database/migrations"

def legacy(con):
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript("""
    CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY);
    CREATE TABLE conversations(id TEXT PRIMARY KEY,title TEXT,created_at TEXT,archived INTEGER DEFAULT 0);
    CREATE TABLE communications(request_id TEXT PRIMARY KEY,prompt TEXT,response TEXT,created_at TEXT,status TEXT);
    CREATE TABLE conversation_messages(conversation_id TEXT REFERENCES conversations(id),request_id TEXT UNIQUE REFERENCES communications(request_id));
    INSERT INTO auth_accounts VALUES(1);
    INSERT INTO conversations VALUES('old','Legacy','2026-01-01',0);
    INSERT INTO communications VALUES('r','Question','Answer','2026-01-01','ok');
    INSERT INTO conversation_messages VALUES('old','r');
    """)

@pytest.mark.parametrize("upgrade",[False,True])
def test_real_migrations(tmp_path,upgrade):
    with closing(sqlite3.connect(tmp_path/"legacy.sqlite")) as con:
        legacy(con)
        if upgrade:
            root=tmp_path/"migrations"
            root.mkdir()
            for p in sorted(ROOT.glob("*.sql"))[:5]:
                shutil.copyfile(p,root/p.name)
            migrate(con,root)
            with con:
                con.execute("UPDATE conversation_metadata SET owner_account_id=1 WHERE conversation_id='old'")
                con.execute("INSERT INTO conversation_organization(conversation_id,folder,tags) VALUES('old','Archive','[]')")
            for p in sorted(ROOT.glob("*.sql"))[5:]:
                shutil.copyfile(p,root/p.name)
                migrate(con,root)
        else:
            migrate(con,ROOT)
        migrate(con,ROOT)
        assert con.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()==[(i,) for i in range(1,19)]
        assert con.execute("SELECT role,content FROM conversation_message_details ORDER BY role").fetchall()==[("assistant","Answer"),("user","Question")]
        if upgrade:
            assert con.execute("SELECT owner_account_id FROM conversation_metadata WHERE conversation_id='old'").fetchone()==(1,)
            assert con.execute("SELECT folder FROM conversation_organization WHERE conversation_id='old'").fetchone()==("Archive",)
        with con:
            con.execute("INSERT INTO conversations VALUES('new','New','2026-01-02',0)")
            con.execute("INSERT INTO communications VALUES('r2','Q2','A2','2026-01-02','ok')")
            con.execute("INSERT INTO conversation_messages VALUES('new','r2')")
        assert con.execute("SELECT count(*) FROM message_records").fetchone()==(4,)
        assert con.execute("SELECT revision FROM conversation_metadata WHERE conversation_id='new'").fetchone()==(2,)
        assert con.execute("PRAGMA foreign_key_check").fetchall()==[]
        assert con.execute("PRAGMA integrity_check").fetchall()==[("ok",)]


@pytest.mark.parametrize("table",[
    "research_skill_proposals","research_skill_test_runs","research_skill_reviews",
    "research_skill_installations","research_skill_policies","research_skill_policy_history","master_skill_learning","skill_registry_versions",
])
def test_backup_rejects_missing_migrated_skill_table(tmp_path,table):
    from database.recovery import copy_database
    source=tmp_path/"source.sqlite"
    destination=tmp_path/"backup.sqlite"
    with closing(sqlite3.connect(source)) as con:
        legacy(con)
        migrate(con,ROOT)
        # Simulate schema damage with foreign keys disabled, retaining migration ledger.
        con.execute("PRAGMA foreign_keys=OFF")
        with con:
            con.execute('DROP TABLE "'+table+'"')
    with pytest.raises(ValueError,match="Missing migrated skill table: "+table):
        copy_database(source,destination)
    assert not destination.exists()


def test_migrated_skill_schema_backup(tmp_path):
    from database.recovery import copy_database
    source=tmp_path/"source.sqlite"
    destination=tmp_path/"backup.sqlite"
    with closing(sqlite3.connect(source)) as con:
        legacy(con)
        migrate(con,ROOT)
    copy_database(source,destination)
    with closing(sqlite3.connect(destination)) as con:
        assert con.execute("SELECT max(version) FROM schema_migrations").fetchone()==(18,)
        assert con.execute("PRAGMA integrity_check").fetchone()==("ok",)
        assert con.execute("PRAGMA foreign_key_check").fetchall()==[]

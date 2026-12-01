import sqlite3
import pytest
from security.capability_gateway import CAPABILITIES, active_capability, delegated

@pytest.fixture
def con():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY, role TEXT, disabled INTEGER);
        CREATE TABLE main_admin_identity(id INTEGER PRIMARY KEY, account_id INTEGER);
        CREATE TABLE ai_admin_identity(id INTEGER PRIMARY KEY, enabled INTEGER);
        CREATE TABLE ai_admin_permissions(capability TEXT PRIMARY KEY, enabled INTEGER);
        CREATE TABLE ai_control(id INTEGER PRIMARY KEY, paused INTEGER);
        INSERT INTO auth_accounts VALUES(1,'admin',0),(2,'user',0);
        INSERT INTO main_admin_identity VALUES(1,1);
        INSERT INTO ai_admin_identity VALUES(1,1);
        INSERT INTO ai_control VALUES(1,0);
    """)
    db.executemany("INSERT INTO ai_admin_permissions VALUES (?,1)", [(c,) for c in CAPABILITIES])
    yield db
    db.close()

@pytest.mark.parametrize("capability", CAPABILITIES)
@pytest.mark.parametrize("personality", ["male","female",None])
def test_shared_authority(con, capability, personality):
    assert active_capability(con,1,capability,personality)
    assert not active_capability(con,2,capability,personality)
    con.execute("UPDATE ai_admin_permissions SET enabled=0 WHERE capability=?", (capability,))
    assert not active_capability(con,1,capability,personality)

@pytest.mark.parametrize("sql", [
    "UPDATE ai_control SET paused=1",
    "DELETE FROM ai_control",
    "UPDATE ai_admin_identity SET enabled=0",
    "DELETE FROM ai_admin_identity",
    "UPDATE auth_accounts SET disabled=1 WHERE id=1",
    "DELETE FROM main_admin_identity",
])
def test_shared_denial(con,sql):
    con.execute(sql)
    for p in ("male","female"):
        assert not active_capability(con,1,"research",p)

def test_unknown_capability_and_personality(con):
    con.execute("INSERT INTO ai_admin_permissions VALUES ('arbitrary_shell',1)")
    assert not delegated(con,"arbitrary_shell")
    assert not active_capability(con,1,"research","admin")
    assert not active_capability(con,1,"research","both")


@pytest.mark.parametrize("personality", ["male", "female"])
def test_scope_matrix(con, personality):
    from security.capability_gateway import OPERATIONS, operation_allowed
    for operation, capability in OPERATIONS.items():
        for candidate in CAPABILITIES:
            assert operation_allowed(con,1,operation,candidate,personality) == (candidate == capability)
    for operation in ("network_fetch","install_package","execute_shell","execute_update","grant_permission"):
        for capability in CAPABILITIES:
            assert not operation_allowed(con,1,operation,capability,personality)


def test_invalid_scope_types(con):
    from security.capability_gateway import operation_allowed, proposal_allowed
    for invalid in (None, True, [], {}, 1):
        assert not operation_allowed(con,1,invalid,"research")
        assert not proposal_allowed(con,1,invalid)

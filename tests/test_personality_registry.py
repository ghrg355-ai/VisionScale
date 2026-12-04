import sqlite3
import pytest
from private_ai.personalities.registry import PERSONALITIES, resolve, model_payload, registry


@pytest.fixture
def con():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE ai_admin_identity(id INTEGER PRIMARY KEY, enabled INTEGER);
        CREATE TABLE ai_control(id INTEGER PRIMARY KEY, paused INTEGER);
        CREATE TABLE ai_admin_permissions(capability TEXT PRIMARY KEY, enabled INTEGER);
        INSERT INTO ai_admin_identity VALUES (1,1);
        INSERT INTO ai_control VALUES (1,0);
        INSERT INTO ai_admin_permissions VALUES ('research',1),('diagnostics',0),('unknown',1);
    """)
    yield db
    db.close()


def snapshot(con):
    return registry(con, "local-model", ("research", "diagnostics", "draft_update"))


def test_exactly_two_equal_personalities(con):
    result = snapshot(con)
    assert set(PERSONALITIES) == {"male", "female"}
    assert [p["id"] for p in result["personalities"]] == ["male", "female"]
    assert result["identity"] == "central_private_ai"
    assert all("permissions" not in p and "model" not in p for p in result["personalities"])
    assert result["shared_policy"] == {
        "model": "local-model", "enabled": True,
        "delegated_permissions": {"research": True, "diagnostics": False, "draft_update": False},
        "approval_required": True, "execution_authorized": False,
    }


@pytest.mark.parametrize("bad", ["both", "admin", "Male", "", None, {}, True])
def test_invalid_personality(bad):
    with pytest.raises(ValueError):
        resolve(bad)


def test_same_model_and_distinct_style():
    male = model_payload("male", "hello", "local-model", True)
    female = model_payload("female", "hello", "local-model", True)
    assert male.pop("system") != female.pop("system")
    assert male == female == {"model": "local-model", "prompt": "hello", "stream": True}


@pytest.mark.parametrize("statement", [
    "UPDATE ai_admin_identity SET enabled=0",
    "UPDATE ai_control SET paused=1",
    "DELETE FROM ai_admin_identity",
    "DELETE FROM ai_control",
])
def test_fail_closed(con, statement):
    con.execute(statement)
    policy = snapshot(con)["shared_policy"]
    assert not policy["enabled"]
    assert not any(policy["delegated_permissions"].values())
    assert not policy["execution_authorized"]


def test_policy_changes_shared(con):
    con.execute("UPDATE ai_admin_permissions SET enabled=0 WHERE capability='research'")
    assert not snapshot(con)["shared_policy"]["delegated_permissions"]["research"]
    con.execute("UPDATE ai_admin_permissions SET enabled=1 WHERE capability='diagnostics'")
    assert snapshot(con)["shared_policy"]["delegated_permissions"]["diagnostics"]


@pytest.mark.parametrize("personality", ["male", "female"])
def test_existing_diagnostic_contract(personality):
    payload = model_payload(personality, "If a read-only system diagnostic is needed, create a diagnostic proposal", "local-model")
    assert payload["format"]["properties"]["capability"]["enum"] == ["diagnostics"]
    assert payload["options"]["temperature"] == 0


@pytest.mark.parametrize("prompt,model,stream", [("", "local", False), ("hello", "", False), ("hello", "local", 1)])
def test_invalid_payload(prompt, model, stream):
    with pytest.raises(ValueError):
        model_payload("male", prompt, model, stream)

@pytest.mark.parametrize("stream", [False, True])
def test_free_form_emotional_expression_is_distinct_but_equal(stream):
    male = model_payload("male", "Explain this in Bengali", "local-model", stream)
    female = model_payload("female", "Explain this in Bengali", "local-model", stream)
    man, woman = male.pop("system"), female.pop("system")
    assert male == female == {"model": "local-model", "prompt": "Explain this in Bengali", "stream": stream}
    assert "steady rhythm" in man and "steady rhythm" not in woman
    assert "varied rhythm" in woman and "varied rhythm" not in man
    for guidance in (man, woman):
        assert "calm, neutral tone by default" in guidance
        assert "neutral, warm, excited, empathetic, reassuring, or serious" in guidance
        assert "honor an explicit tone request" in guidance
        assert "or claim to have feelings" in guidance
        assert "permissions, required approvals, or tool access" in guidance


@pytest.mark.parametrize("personality", ["male", "female"])
def test_structured_proposal_excludes_expression(personality):
    prompt = "If a read-only system diagnostic is needed, create a diagnostic proposal"
    payload = model_payload(personality, prompt, "local-model")
    assert "format" in payload
    assert "Expressive style" not in payload["system"]
    assert "without the external authorization gateway" in payload["system"]

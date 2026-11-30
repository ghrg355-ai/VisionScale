import hashlib
import sqlite3
import pytest
from security.service_credentials import verify_service_credential

OLD = 'a' * 40
NEW = 'b' * 40
NOW = 100
ENV = {'VISION_AI_SERVICE_TOKEN': OLD, 'VISION_AI_SERVICE_EXPIRY': '101'}


@pytest.fixture
def con():
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE ai_service_credentials(id INTEGER PRIMARY KEY, digest TEXT, expires INTEGER)')
    yield db
    db.close()


def check(con, token=OLD, env=ENV):
    return verify_service_credential(con, 'Bearer ' + token, NOW, env)


@pytest.mark.parametrize('header', ['', 'bearer ' + OLD, 'Bearer ', 'Bearer ' + 'x'*4096, OLD])
def test_invalid_header(con, header):
    assert not verify_service_credential(con, header, NOW, ENV)


def test_bootstrap_environment(con):
    assert check(con)
    assert not check(con, NEW)
    assert not check(con, env={})
    assert not check(con, env={'VISION_AI_SERVICE_TOKEN': 'short'})
    # Compatibility for an existing operator-provisioned token without expiry.
    assert check(con, env={'VISION_AI_SERVICE_TOKEN': OLD})


@pytest.mark.parametrize('expiry', ['100', '99', 'invalid'])
def test_environment_expiry(con, expiry):
    assert not check(con, env={**ENV, 'VISION_AI_SERVICE_EXPIRY': expiry})


def test_rotation_and_revocation(con):
    digest = hashlib.sha256(NEW.encode()).hexdigest()
    con.execute('INSERT INTO ai_service_credentials VALUES (1,?,101)', (digest,))
    assert check(con, NEW)
    assert not check(con)
    con.execute('UPDATE ai_service_credentials SET expires=100')
    assert not check(con, NEW)
    assert not check(con)
    con.execute('UPDATE ai_service_credentials SET expires=0')
    assert not check(con, NEW)
    assert not check(con)


@pytest.mark.parametrize('digest,expiry', [('é'*64,101),('bad',101),('0'*64,'invalid')])
def test_corrupted_stored_credential_fails_closed(con, digest, expiry):
    con.execute('INSERT INTO ai_service_credentials VALUES (1,?,?)', (digest,expiry))
    assert not check(con)

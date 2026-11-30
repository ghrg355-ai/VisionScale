import io
import json
import sqlite3
import pytest
from private_ai.personalities import workspace as w

@pytest.fixture
def con():
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY)')
    db.executemany('INSERT INTO auth_accounts VALUES (?)',[(1,),(2,)])
    db.execute('PRAGMA foreign_keys=ON')
    w.schema(db)
    yield db
    db.close()

def test_lock_and_switch(con):
    w.select(con,1,'male')
    token=w.begin(con,1)
    assert w.current(con,1,token)
    assert w.begin(con,1) is None
    w.select(con,1,'female')
    w.select(con,1,'male')
    assert not w.current(con,1,token)
    assert w.begin(con,1) is None
    w.release(con,1,'wrong')
    assert w.begin(con,1) is None
    w.release(con,1,token)
    assert w.begin(con,1)

def test_note_isolation_and_edit(con):
    key=w.note(con,1,'male','private')
    shared=w.note(con,1,'shared','shared')
    assert w.context(con,1,'female')['notes']==[('shared','shared')]
    assert not w.edit_note(con,2,key,'shared','wrong')
    token=w.begin(con,1)
    assert w.edit_note(con,1,key,'female','changed')
    assert not w.current(con,1,token)
    assert w.context(con,1,'male')['notes']==[('shared','shared')]
    assert not w.delete_note(con,2,shared)
    assert w.delete_note(con,1,shared)
    assert w.context(con,1,'female')['notes']==[('female','changed')]

def test_retention_and_clear(con):
    w.save_exchange(con,1,'male','old','answer')
    con.execute('UPDATE personality_exchanges SET created_at=1')
    w.save_exchange(con,1,'female','fresh','answer')
    assert w.context(con,1,'male')['history']==[]
    assert w.set_retention(con,1,6)==1
    assert w.retention(con,1)==6
    assert w.clear_history(con,1,'female')==1
    assert w.context(con,1,'female')['history']==[]

@pytest.mark.parametrize('months',[0,2,True,'6',None])
def test_invalid_retention(con,months):
    with pytest.raises(ValueError): w.set_retention(con,1,months)

def test_stream_transport(monkeypatch):
    def open_model(req,timeout):
        payload=json.loads(req.data)
        assert payload['stream'] is True
        assert 'Female AI' in payload['system']
        assert req.full_url.endswith('/api/generate')
        return io.BytesIO(b'{"response":"one","done":false}\n{"response":"two","done":true}\n')
    monkeypatch.setattr(w.urllib.request,'urlopen',open_model)
    assert list(w.stream('female','hello','local-model',{}))==['one','two']

@pytest.mark.parametrize('raw',[b'',b'{"response":"partial"}\n',b'{"error":"bad"}\n',b'{"response":1,"done":true}\n',b'{"response":"","done":true}\n'])
def test_stream_rejects_incomplete(monkeypatch,raw):
    monkeypatch.setattr(w.urllib.request,'urlopen',lambda *a,**k:io.BytesIO(raw))
    with pytest.raises(ValueError): list(w.stream('male','hello','local-model',{}))


def test_longer_retention_cannot_restore_expired_history(con):
    w.save_exchange(con,1,'male','expired','answer')
    con.execute("UPDATE personality_exchanges SET created_at=unixepoch('now','-2 months')")
    assert not w.context(con,1,'male')['history']
    assert w.set_retention(con,1,12)==1
    assert not w.context(con,1,'male')['history']

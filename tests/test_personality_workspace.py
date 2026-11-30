import sqlite3
import pytest
from private_ai.personalities import workspace as w

def test_isolation():
    con=sqlite3.connect(":memory:")
    con.execute("CREATE TABLE auth_accounts(id INTEGER PRIMARY KEY)")
    w.schema(con)
    w.select(con,1,"male")
    w.save_exchange(con,1,"male","private","answer")
    w.note(con,1,"male","male note")
    w.note(con,1,"shared","shared note")
    w.note(con,2,"shared","other account")
    w.select(con,1,"female")
    assert w.selection(con,1)=="female"
    assert w.context(con,1,"female")=={"history":[],"notes":[("shared","shared note")]}
    assert w.context(con,1,"male")["history"]==[("private","answer")]
    with pytest.raises(ValueError): w.select(con,1,"both")

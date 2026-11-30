"""Worker reply boundary regression cases."""
import sys
from types import SimpleNamespace
import pytest
from private_ai.learning import skill_process as process

pytestmark=pytest.mark.skipif(sys.platform!="linux",reason="Linux resource-limited worker")
ARTIFACT={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}
POLICY={"operations":["strip"],"max_input":4096,"max_output":16384}

@pytest.mark.parametrize("reply",[b'{"output":"a","output":"b"}',b'['*5000+b'0'+b']'*5000,b'\xff',b'{"output":"a","extra":1}'])
def test_malformed_reply(monkeypatch,reply):
    monkeypatch.setattr(process.subprocess,"run",lambda *a,**kw:SimpleNamespace(stdout=reply))
    with pytest.raises(ValueError,match="Invalid worker response"):
        process.execute_isolated(ARTIFACT,"a",POLICY)

def test_decoder_recursion_error(monkeypatch):
    monkeypatch.setattr(process.subprocess,"run",lambda *a,**kw:SimpleNamespace(stdout=b'{}'))
    def fail(*args,**kwargs):
        raise RecursionError("decoder depth")
    monkeypatch.setattr(process.json,"loads",fail)
    with pytest.raises(ValueError,match="Invalid worker response"):
        process.execute_isolated(ARTIFACT,"a",POLICY)

def test_oversized_reply(monkeypatch):
    monkeypatch.setattr(process.subprocess,"run",lambda *a,**kw:SimpleNamespace(stdout=b'x'*200001))
    with pytest.raises(ValueError,match="Worker response too large"):
        process.execute_isolated(ARTIFACT,"a",POLICY)

def test_over_policy_reply(monkeypatch):
    monkeypatch.setattr(process.subprocess,"run",lambda *a,**kw:SimpleNamespace(stdout=b'{"output":"abc"}'))
    with pytest.raises(ValueError,match="Invalid worker response"):
        process.execute_isolated(ARTIFACT,"a",dict(POLICY,max_output=2))

@pytest.mark.parametrize("value",["  বাংলা Café 😀  ","😀"*4096,"\ud800","__import__('os')"])
def test_actual_worker(value):
    assert process.execute_isolated(ARTIFACT,value,POLICY)==value.strip()

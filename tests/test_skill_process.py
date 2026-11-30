"""Real Linux worker tests and fail-closed transport regression cases."""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
import pytest
from private_ai.learning import skill_process as process

pytestmark=pytest.mark.skipif(sys.platform!="linux",reason="Linux resource-limited worker")
ARTIFACT={"operations":["strip"],"cases":[{"input":" a ","expected":"a"}]}
POLICY={"operations":["strip"],"max_input":4096,"max_output":16384}

@pytest.mark.parametrize("value",["  বাংলা Café 😀  ","__import__('os')","😀"*4096,"\x00"*4096,"\ud800"])
def test_real_worker(value):
    assert process.execute_isolated(ARTIFACT,value,POLICY)==value.strip()

def test_worker_policy_limits():
    with pytest.raises(ValueError,match="Policy input"):
        process.execute_isolated(ARTIFACT,"abcd",dict(POLICY,max_input=3))
    with pytest.raises(ValueError,match="Policy output"):
        process.execute_isolated(ARTIFACT,"abcd",dict(POLICY,max_output=3))
    with pytest.raises(ValueError,match="Operation denied"):
        process.execute_isolated(ARTIFACT,"abc",dict(POLICY,operations=["casefold"]))

def test_actual_worker_resource_configuration():
    worker=Path(process.__file__).with_name("skill_worker.py")
    code=("import runpy,resource,sys;"
          "runpy.run_path(sys.argv[1])['main']();"
          "assert resource.getrlimit(resource.RLIMIT_CPU)==(1,1);"
          "assert resource.getrlimit(resource.RLIMIT_AS)==(134217728,134217728);"
          "assert resource.getrlimit(resource.RLIMIT_CORE)==(0,0)")
    result=subprocess.run([sys.executable,"-I","-B","-S","-c",code,str(worker)],
        input=json.dumps({"operations":["strip"],"value":" a ","max_output":2}).encode(),
        capture_output=True,check=True,timeout=3)
    assert json.loads(result.stdout)=={"output":"a"}

def test_timeout_rejected(monkeypatch):
    def timeout(*args,**kwargs):
        assert kwargs["timeout"]==3
        assert kwargs["env"]=={} and kwargs["close_fds"] is True
        raise subprocess.TimeoutExpired(args[0],3)
    monkeypatch.setattr(process.subprocess,"run",timeout)
    with pytest.raises(ValueError,match="exceeded limits"):
        process.execute_isolated(ARTIFACT,"a",POLICY)

@pytest.mark.parametrize("response",[b"not-json",b'{"output":12}',b'{"output":"a","extra":1}'])
def test_invalid_worker_response(monkeypatch,response):
    monkeypatch.setattr(process.subprocess,"run",lambda *a,**kw:SimpleNamespace(stdout=response))
    with pytest.raises(ValueError,match="Invalid worker response"):
        process.execute_isolated(ARTIFACT,"a",POLICY)

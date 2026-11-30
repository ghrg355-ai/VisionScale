"""Trusted worker for declarative text only; not an arbitrary-code sandbox."""
import json
import sys

def main():
    import resource
    resource.setrlimit(resource.RLIMIT_CPU,(1,1))
    resource.setrlimit(resource.RLIMIT_AS,(128*1024*1024,128*1024*1024))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from skill_test_runner import transform
    raw=sys.stdin.buffer.read(32769)
    if len(raw)>32768:
        raise ValueError("Worker request too large")
    data=json.loads(raw)
    if not isinstance(data,dict) or set(data)!={"operations","value","max_output"}:
        raise ValueError("Invalid worker request")
    limit=data["max_output"]
    if type(limit) is not int or not 1<=limit<=16384:
        raise ValueError("Invalid output limit")
    result=transform(data["operations"],data["value"])
    if len(result)>limit:
        raise ValueError("Policy output limit exceeded")
    sys.stdout.write(json.dumps({"output":result},ensure_ascii=True))

if __name__=="__main__":
    try:
        main()
    except Exception:
        sys.exit(1)

"""One-shot narrated video worker, to be run only in an isolated environment."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from multimedia.narrated_video import (
    MAX_AUDIO_BYTES, MAX_IMAGE_BYTES, MAX_OUTPUT_BYTES, MAX_DURATION_MS,
    _check_plan, _probe_output, render,
)

MAX_HEADER = 32768
MAX_BUNDLE = 80 * 1024 * 1024

def _unique(pairs):
    data={}
    for key,value in pairs:
        if key in data:
            raise ValueError("Duplicate request key")
        data[key]=value
    return data

def pack(header, data=b""):
    raw=json.dumps(header,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
    if not 0<len(raw)<=MAX_HEADER or type(data) is not bytes or len(data)>MAX_BUNDLE:
        raise ValueError("Worker request out of bounds")
    return len(raw).to_bytes(4,"big")+raw+data

def asset_limits(plan,synthesize):
    import re
    scenes,_,_,duration=_check_plan(plan,synthesize)
    limits={}
    for scene in scenes:
        limits[scene["image"]]=({".png",".jpg",".jpeg"},MAX_IMAGE_BYTES)
    for wav in [scene.get("narration_wav") for scene in scenes]+[plan.get("music_wav")]:
        if wav is not None:
            limits[wav]=({".wav"},MAX_AUDIO_BYTES)
    for name,(ext,_) in limits.items():
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}",name) or Path(name).suffix.lower() not in ext:
            raise ValueError("Invalid filename in render manifest")
    return limits,duration

def _read(stream,n):
    data=stream.read(n)
    if len(data)!=n:
        raise ValueError("Truncated worker request")
    return data

def _end(stream):
    if stream.read(1):
        raise ValueError("Unexpected worker payload")

def run(mode,stream):
    size=int.from_bytes(_read(stream,4),"big")
    if not 0<size<=MAX_HEADER:
        raise ValueError("Request header exceeds limit")
    header=json.loads(_read(stream,size),object_pairs_hook=_unique)
    if not isinstance(header,dict):
        raise ValueError("Invalid header")
    with tempfile.TemporaryDirectory(prefix="vs-narrated-worker-") as tmp:
        work=Path(tmp)
        if mode=="render":
            if set(header)!={"plan","synthesize","asset_sizes"} or type(header["synthesize"]) is not bool:
                raise ValueError("Invalid render request")
            limits,_=asset_limits(header["plan"],header["synthesize"])
            sizes=header["asset_sizes"]
            if not isinstance(sizes,dict) or set(sizes)!=set(limits):
                raise ValueError("Request must contain only referenced assets")
            if any(type(v) is not int or not 0<v<=limits[k][1] for k,v in sizes.items()) or sum(sizes.values())>MAX_BUNDLE:
                raise ValueError("Media bundle exceeds its limits")
            assets=work/"assets";assets.mkdir()
            for name in sorted(sizes):
                (assets/name).write_bytes(_read(stream,sizes[name]))
            _end(stream)
            target=work/"output.mp4"
            render(header["plan"],assets,target,synthesize=header["synthesize"])
            return target.read_bytes()
        if mode=="verify":
            if set(header)!={"duration_ms","size"} or type(header["duration_ms"]) is not int or not 1000<=header["duration_ms"]<=MAX_DURATION_MS or type(header["size"]) is not int or not 0<header["size"]<=MAX_OUTPUT_BYTES:
                raise ValueError("Invalid verification request")
            data=_read(stream,header["size"])
            _end(stream)
            path=work/"output.mp4";path.write_bytes(data)
            result=_probe_output(path,header["duration_ms"])
            return json.dumps({**result,"sha256":hashlib.sha256(data).hexdigest()},sort_keys=True).encode()
        raise ValueError("Unknown worker mode")

if __name__=="__main__":
    try:
        if len(sys.argv)!=2:
            raise ValueError("Choose a worker mode")
        sys.stdout.buffer.write(run(sys.argv[1],sys.stdin.buffer))
    except (OSError,ValueError,KeyError,TypeError):
        sys.exit(1)

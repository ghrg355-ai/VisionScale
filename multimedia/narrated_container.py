"""Private host operator only. Never grant the HTTP process access to Docker."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
from uuid import uuid4

from backend.services.media_bounded_process import bounded_run
from backend.services.media_container_cleanup import ensure_removed
from multimedia.narrated_video import MAX_OUTPUT_BYTES, WIDTH, HEIGHT, _asset
from workers.processing_narrated import MAX_BUNDLE, asset_limits, pack

def _require_image(image):
    if not isinstance(image,str) or not re.fullmatch(r"sha256:[0-9a-f]{64}",image):
        raise ValueError("Pinned local worker image ID required")

def _run(image, mode, payload, limit):
    _require_image(image)
    name="vision-narrated-"+uuid4().hex
    command=["docker","run","--rm","--name",name,"--pull","never","-i","--network","none",
             "--user","10001:10001","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges:true",
             "--memory","1024m","--memory-swap","1024m","--cpus","1","--pids-limit","96",
             "--tmpfs","/tmp:rw,noexec,nosuid,nodev,size=384m","--entrypoint","python",
             image,"-m","workers.processing_narrated",mode]
    try:
        return bounded_run(command,payload,330 if mode=="render" else 30,limit=limit)
    finally:
        ensure_removed(name)

def render_isolated(plan,assets,output,*,image,synthesize=False):
    _require_image(image)
    if type(synthesize) is not bool:
        raise ValueError("Invalid speech synthesis flag")
    limits,total=asset_limits(plan,synthesize)
    root=Path(assets).resolve(strict=True)
    target=Path(output)
    if not root.is_dir() or target.suffix.lower()!=".mp4" or target.exists() or target.is_symlink():
        raise ValueError("Choose an existing asset directory and a new MP4 filename")
    parent=target.parent.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix=".vs-narrated-isolated-",dir=parent) as directory:
        work=Path(directory)
        sizes,parts={},[]
        remaining=MAX_BUNDLE
        staged=work/"input"
        for name in sorted(limits):
            extensions,cap=limits[name]
            data=_asset(root,name,extensions,min(remaining,cap),staged).read_bytes()
            remaining-=len(data);sizes[name]=len(data);parts.append(data)
        packet=pack({"plan":plan,"synthesize":synthesize,"asset_sizes":sizes},b"".join(parts))
        del parts
        output_bytes=_run(image,"render",packet,MAX_OUTPUT_BYTES)
        del packet
        if not 0<len(output_bytes)<=MAX_OUTPUT_BYTES:
            raise ValueError("Worker emitted an invalid video size")
        report=json.loads(_run(image,"verify",pack({"duration_ms":total,"size":len(output_bytes)},output_bytes),4096))
        if not isinstance(report,dict) or report.get("sha256")!=hashlib.sha256(output_bytes).hexdigest() or report.get("bytes")!=len(output_bytes) or report.get("duration_ms")!=total or report.get("audio")!="aac" or (report.get("width"),report.get("height"))!=(WIDTH,HEIGHT):
            raise ValueError("Independent worker verification mismatch")
        completed=work/"verified.mp4";completed.write_bytes(output_bytes)
        target.hardlink_to(completed)
        return report

def main():
    parser=argparse.ArgumentParser(description="Render using two isolated narrated video worker invocations.")
    parser.add_argument("manifest",type=Path)
    parser.add_argument("--assets",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--image",required=True,help="Pinned local image ID from docker image inspect.")
    parser.add_argument("--local-speech",action="store_true")
    a=parser.parse_args()
    try:
        with a.manifest.open("rb") as fd:
            raw=fd.read(32769)
        if len(raw)>32768:
            raise ValueError("Manifest exceeds size limit")
        result=render_isolated(json.loads(raw),a.assets,a.output,image=a.image,synthesize=a.local_speech)
    except (OSError,ValueError,RuntimeError) as exc:
        parser.exit(2,f"Isolated render refused: {exc}\n")
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":
    main()

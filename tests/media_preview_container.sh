#!/usr/bin/env bash
set -euo pipefail
root=$(mktemp -d)
trap 'sudo rm -rf "$root"' EXIT
mkdir "$root/staging" "$root/output"
chmod 755 "$root" "$root/staging"
sudo chown 10001:10001 "$root/output"
id=0123456789abcdef0123456789abcdef
docker run --rm --network none --entrypoint python vision-preview-ci -c 'from PIL import Image; import sys; Image.new("RGB",(32,24),"red").save(sys.stdout.buffer,format="PNG")' > "$root/staging/$id"
chmod 444 "$root/staging/$id"
export VISION_MEDIA_STAGING="$root/staging" VISION_MEDIA_OUTPUT="$root/output"
docker tag vision-preview-ci vision-preview-test
# Use the actual compose configuration, with the already built image.
docker compose -f compose.media-preview.yml build
docker compose -f compose.media-preview.yml run --rm -T --entrypoint python media-preview -c 'import os,socket; assert os.getuid()==10001; assert set(os.listdir("/sys/class/net"))=={"lo"}; assert not os.access("/app",os.W_OK); assert not os.access("/staging",os.W_OK); assert os.access("/output",os.W_OK)'
printf '%s' '{"job":{"owner":"user:1","source_id":"0123456789abcdef0123456789abcdef","kind":"thumbnail"},"record":{"id":"0123456789abcdef0123456789abcdef","owner":"user:1","mime":"image/png"}}' | timeout 90 docker compose -f compose.media-preview.yml run --rm -T media-preview
docker compose -f compose.media-preview.yml run --rm -T --entrypoint python media-preview -c 'import sqlite3; from backend.services.media_preview_storage import PreviewStorage; s=PreviewStorage("/output/previews.db"); c=sqlite3.connect("/output/previews.db"); key,=c.execute("select id from media_previews").fetchone(); mime,data=s.get("user:1",key); assert mime=="image/jpeg" and data.startswith(bytes.fromhex("ffd8")); exec("try:\n s.get(\"user:2\",key)\nexcept LookupError:\n pass\nelse:\n raise AssertionError(\"cross-owner access\")")'

for format in mp4 webm; do
  if [ "$format" = mp4 ]; then
    id=1123456789abcdef0123456789abcdef
    codec=libx264
  else
    id=2123456789abcdef0123456789abcdef
    codec=libvpx-vp9
  fi
  docker run --rm --network none --entrypoint ffmpeg vision-preview-ci -hide_banner -loglevel error -f lavfi -i color=c=blue:s=160x120:r=12 -t 2 -an -c:v "$codec" -f "$format" $([ "$format" = mp4 ] && echo "-movflags frag_keyframe+empty_moov") pipe:1 > "$root/staging/$id"
  chmod 444 "$root/staging/$id"
  for kind in thumbnail clip; do
    printf '{"job":{"owner":"user:1","source_id":"%s","kind":"%s"},"record":{"id":"%s","owner":"user:1","mime":"video/%s"}}' "$id" "$kind" "$id" "$format" | timeout 90 docker compose -f compose.media-preview.yml run --rm -T media-preview
  done
done
docker compose -f compose.media-preview.yml run --rm -T --entrypoint python media-preview -c 'import sqlite3; c=sqlite3.connect("/output/previews.db"); assert dict(c.execute("select mime,count(*) from media_previews where owner=? group by mime",("user:1",)))=={"image/jpeg":3,"video/mp4":2}'

# Exercise the host dispatcher against the actual Docker daemon.
cat > "$root/Dockerfile.timeout" <<'EOF'
FROM vision-preview-ci
ENTRYPOINT ["python","-c","import time; time.sleep(120)"]
EOF
docker build -f "$root/Dockerfile.timeout" -t vision-preview-timeout "$root"
python3 - <<'PYTEST'
import os
import subprocess
from backend.services.media_preview_dispatch import dispatch_preview
key="0123456789abcdef0123456789abcdef"
job={"owner":"user:1","source_id":key,"kind":"thumbnail"}
record={"owner":"user:1","id":key,"mime":"image/png"}
def invoke(image,deadline):
    return dispatch_preview(job,lambda owner,key:record,os.environ["VISION_MEDIA_STAGING"],os.environ["VISION_MEDIA_OUTPUT"],image=image,timeout=deadline)
def containers():
    return set(subprocess.check_output(["docker","ps","-a","--filter","name=vision-preview-","--format","{{.Names}}"],text=True).splitlines())
before=containers()
result=invoke("vision-preview-ci",90)
assert isinstance(result,dict) and result.get("preview_id")
assert containers()==before
try:
    invoke("vision-preview-timeout",5)
except subprocess.TimeoutExpired:
    pass
else:
    raise AssertionError("Expected real worker timeout")
assert containers()==before, "Worker container leaked after timeout"
PYTEST

# Verify independent decoder against actual stored previews.
python3 - <<'PYTEST'
import os
import sqlite3
import subprocess
from pathlib import Path
from backend.services.media_preview_verify_dispatch import verify_preview
output=Path(os.environ["VISION_MEDIA_OUTPUT"])
root=output.parent
def containers():
    return set(subprocess.check_output(["docker","ps","-a","--filter","name=vision-verify-","--format","{{.Names}}"],text=True).splitlines())
before=containers()
with sqlite3.connect(output/"previews.db") as db:
    for mime in ("image/jpeg","video/mp4"):
        data,=db.execute("SELECT data FROM media_previews WHERE mime=? LIMIT 1",(mime,)).fetchone()
        verify_preview(data,mime,image="vision-preview-ci",workspace_parent=root)
        try:
            verify_preview(data[:32],mime,image="vision-preview-ci",workspace_parent=root)
        except subprocess.CalledProcessError:
            pass
        else:
            raise AssertionError("Corrupted preview accepted")
        assert containers()==before
PYTEST

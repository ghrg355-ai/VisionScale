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

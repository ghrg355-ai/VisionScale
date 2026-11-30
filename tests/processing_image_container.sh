#!/usr/bin/env bash
set -euo pipefail
image=$(docker build -q -f Dockerfile.processing-image .)
[[ "$image" =~ ^sha256:[0-9a-f]{64}$ ]]
python - "$image" <<'PY'
import json
import sys
from io import BytesIO
from PIL import Image
from multimedia.image_dispatch import _run
from workers.processing_image import frame, MAX_BYTES

image = sys.argv[1]
source = BytesIO()
Image.new('RGB', (8, 4), 'red').save(source, format='PNG')
for fmt in ('png', 'jpeg', 'webp'):
    spec = dict(kind='image', operation='resize', format=fmt, width=16, height=8)
    output = _run(image, 'transform', frame(dict(mime='image/png', request=spec), source.getvalue()), MAX_BYTES)
    report = json.loads(_run(image, 'verify', frame(dict(mime='image/'+fmt, request=spec), output), 4096))
    import hashlib
    assert report['sha256'] == hashlib.sha256(output).hexdigest()
    assert (report['width'], report['height']) == (16, 8)
print('Three container media round trips passed')
PY

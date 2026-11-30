import json
import subprocess
import sys
from hashlib import sha256
from io import BytesIO
from PIL import Image
import pytest
from workers.processing_image import frame, run

SPEC = dict(kind="image", operation="resize", format="png", width=16, height=8)


def png():
    out = BytesIO()
    Image.new("RGB", (8, 4), "red").save(out, format="PNG")
    return out.getvalue()


def invoke(mode, payload):
    return subprocess.run([sys.executable, "-m", "workers.processing_image", mode], input=payload, capture_output=True, timeout=15)


@pytest.mark.parametrize("fmt", ["png", "jpeg", "webp"])
def test_separate_real_processes(fmt):
    spec = dict(SPEC, format=fmt)
    converted = invoke("transform", frame({"mime": "image/png", "request": spec}, png()))
    assert converted.returncode == 0
    verified = invoke("verify", frame({"mime": "image/" + fmt, "request": spec}, converted.stdout))
    assert verified.returncode == 0
    report = json.loads(verified.stdout)
    assert report["sha256"] == sha256(converted.stdout).hexdigest()
    assert (report["width"], report["height"]) == (16, 8)


@pytest.mark.parametrize("header", [{"mime":"image/jpeg","request":SPEC}, {"mime":"image/png","request":dict(SPEC,operation="background_remove")}, {"mime":"image/png","request":SPEC,"path":"/etc/passwd"}])
def test_reject_header(header):
    result = invoke("transform", frame(header, png()))
    assert result.returncode != 0 and result.stdout == b""


def test_duplicate_keys():
    raw = b'{"mime":"image/png","mime":"image/jpeg","request":{}}'
    with pytest.raises(ValueError, match="Duplicate"):
        run("transform", BytesIO(len(raw).to_bytes(4,"big") + raw + png()))


def test_bad_verified_dimensions():
    result = invoke("verify", frame({"mime":"image/png","request":SPEC}, png()))
    assert result.returncode != 0 and result.stdout == b""


def test_oversized_header():
    with pytest.raises(ValueError):
        run("transform", BytesIO((4097).to_bytes(4,"big")))

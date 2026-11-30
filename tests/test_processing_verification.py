from hashlib import sha256
from io import BytesIO
import shutil
import subprocess
from PIL import Image
import pytest
from multimedia.processing_verification import verify_output


def image_data(fmt):
    out = BytesIO()
    Image.new("RGB", (16, 8), "red").save(out, format=fmt)
    return out.getvalue()


def spec(kind="image", fmt="png", w=16, h=8):
    return dict(kind=kind, operation="resize", format=fmt, width=w, height=h)


@pytest.mark.parametrize("fmt", ["png", "jpeg", "webp"])
def test_real_image(fmt):
    data = image_data(fmt.upper())
    result = verify_output(data, spec(fmt=fmt))
    assert result["sha256"] == sha256(data).hexdigest()
    assert result["size"] == len(data)
    assert result["mime"] == "image/" + fmt


def test_wrong_image_format():
    with pytest.raises(ValueError):
        verify_output(image_data("JPEG"), spec())


def test_wrong_dimensions():
    with pytest.raises(ValueError, match="dimensions mismatch"):
        verify_output(image_data("PNG"), spec(w=32))


def test_truncated_image():
    with pytest.raises(ValueError):
        verify_output(image_data("PNG")[:32], spec())


@pytest.mark.parametrize("data", [b"", "not bytes", b"not media"])
def test_invalid_output(data):
    with pytest.raises(ValueError):
        verify_output(data, spec())


@pytest.mark.parametrize("duration", [None, True, float("nan"), 121])
def test_video_duration_required(duration):
    with pytest.raises(ValueError, match="source duration required"):
        verify_output(b"x", spec("video", "mp4"), source_duration=duration)


@pytest.mark.parametrize("fmt,codec", [("mp4", "libx264"), ("webm", "libvpx-vp9")])
def test_real_video(tmp_path, fmt, codec):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg required")
    path = tmp_path / ("video." + fmt)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=16x16:r=10:d=1", "-c:v", codec, "-threads", "1", str(path)], check=True)
    data = path.read_bytes()
    request = spec("video", fmt, h=16)
    assert verify_output(data, request, source_duration=1)["sha256"] == sha256(data).hexdigest()
    with pytest.raises(ValueError, match="duration mismatch"):
        verify_output(data, request, source_duration=2)

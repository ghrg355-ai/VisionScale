import shutil
import subprocess
import pytest
from multimedia.video_processing import process_video

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg required")

@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    path = tmp_path_factory.mktemp("video") / "source.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=32x32:r=10:d=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-threads", "1", str(path)], check=True)
    return path.read_bytes()


def spec(op, fmt="mp4", w=32, h=32):
    return dict(kind="video", operation=op, format=fmt, width=w, height=h)

@pytest.mark.parametrize("op,fmt,w,h", [("resize","mp4",16,16), ("upscale","mp4",64,64), ("restore","mp4",32,32), ("compress","mp4",32,32), ("convert","webm",32,32), ("metadata_strip","mp4",32,32)])
def test_real_video(sample,op,fmt,w,h):
    result=process_video(sample,"video/mp4",spec(op,fmt,w,h),audio=False)
    assert result["metadata"]["width"] == w
    assert result["metadata"]["height"] == h
    assert abs(result["metadata"]["duration"]-1) <= 0.15
    assert result["output_bytes"] == len(result["data"])

@pytest.mark.parametrize("request_spec,opts", [(spec("resize",w=31),{}), (spec("compress",w=64),{}), (spec("upscale",w=16),{}), (spec("resize"),{"quality":True}), (spec("resize"),{"audio":"yes"})])
def test_invalid_video_options(sample,request_spec,opts):
    with pytest.raises(ValueError):
        process_video(sample,"video/mp4",request_spec,**opts)


def test_invalid_video():
    with pytest.raises(ValueError):
        process_video(b"invalid", "video/mp4", spec("resize"))

"""Run only in an isolated resource-limited worker with no network."""
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path

MAX_BYTES = 64 * 1024 * 1024

def validate_video(path, mime):
    formats = {"video/mp4": "mp4", "video/webm": "webm"}
    if mime not in formats:
        raise ValueError("Unsupported video type")
    path = Path(path).resolve(strict=True)
    if not path.is_file() or not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError("Invalid video size")
    fmt = formats[mime]
    try:
        probe = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
            "-f", fmt, "-show_entries",
            "format=duration,format_name:stream=codec_type,codec_name,width,height,avg_frame_rate",
            "-of", "json", str(path)], capture_output=True, check=True, timeout=15)
        data = json.loads(probe.stdout)
        streams = data["streams"]
        videos = [s for s in streams if s["codec_type"] == "video"]
        if len(videos) != 1 or len(streams) > 2 or any(s["codec_type"] not in ("video", "audio") for s in streams):
            raise ValueError("Unsupported stream layout")
        v = videos[0]
        width, height = int(v["width"]), int(v["height"])
        fps = float(Fraction(v["avg_frame_rate"]))
        duration = float(data["format"]["duration"])
        if not (0 < width <= 3840 and 0 < height <= 2160 and 0 < fps <= 60 and math.isfinite(duration) and 0 < duration <= 120):
            raise ValueError("Video exceeds processing limits")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
            "-protocol_whitelist", "file", "-threads", "1", "-f", fmt,
            "-i", str(path), "-map", "0:v:0", "-map", "0:a?",
            "-f", "null", "-"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True, timeout=120)
        return {"width": width, "height": height, "fps": fps, "duration": duration, "codec": v["codec_name"]}
    except (subprocess.SubprocessError, KeyError, TypeError, ZeroDivisionError, OSError) as exc:
        raise ValueError("Video validation failed") from exc

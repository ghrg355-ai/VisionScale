"""Local video thumbnails; requires isolated worker and trusted staged path."""
import math
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from backend.services.media_video_validation import validate_video
from backend.services.media_preview import image_preview

def video_thumbnail(path, mime, timestamp=None):
    path = Path(path).resolve(strict=True)
    metadata = validate_video(path, mime)
    duration = metadata["duration"]
    if timestamp is None:
        timestamp = min(duration / 2, 5.0)
    if type(timestamp) not in (int, float) or not math.isfinite(timestamp) or not 0 <= timestamp < duration:
        raise ValueError("Invalid thumbnail timestamp")
    with TemporaryDirectory() as directory:
        target = Path(directory) / "frame.jpg"
        try:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                "-protocol_whitelist", "file", "-threads", "1",
                "-f", {"video/mp4":"mp4","video/webm":"webm"}[mime],
                "-ss", str(timestamp), "-i", str(path), "-map", "0:v:0",
                "-frames:v", "1", "-vf", "scale=480:480:force_original_aspect_ratio=decrease:force_divisible_by=2",
                "-an", "-map_metadata", "-1", "-c:v", "mjpeg", "-threads", "1",
                "-f", "image2", str(target)], check=True, timeout=20,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with target.open("rb") as stream:
                data = stream.read(512 * 1024 + 1)
            if len(data) > 512 * 1024:
                raise ValueError("Thumbnail exceeds limit")
            preview = image_preview(BytesIO(data), "image/jpeg")
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("Thumbnail generation failed") from exc
    return {**metadata, "timestamp": timestamp, "preview_type": preview["preview_type"],
            "preview_width": preview["preview_width"], "preview_height": preview["preview_height"],
            "preview_bytes": preview["preview_bytes"]}

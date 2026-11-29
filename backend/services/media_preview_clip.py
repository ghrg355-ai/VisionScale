"""Requires isolated resource-limited worker and trusted immutable staged input."""
import math
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from backend.services.media_video_validation import validate_video

MAX_PREVIEW_BYTES = 8 * 1024 * 1024

def preview_clip(path, mime, *, start=0, end=None, audio=False):
    path = Path(path).resolve(strict=True)
    metadata = validate_video(path, mime)
    duration = metadata["duration"]
    if type(start) not in (int, float) or not math.isfinite(start) or not 0 <= start < duration:
        raise ValueError("Invalid start")
    if end is None:
        end = min(start + 10, duration)
    if type(end) not in (int, float) or not math.isfinite(end) or not start < end <= duration or end-start > 15:
        raise ValueError("Invalid end")
    if type(audio) is not bool:
        raise ValueError("Invalid audio option")
    with TemporaryDirectory() as directory:
        target = Path(directory) / "preview.mp4"
        args = ["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                "-protocol_whitelist", "file", "-threads", "1",
                "-f", {"video/mp4":"mp4","video/webm":"webm"}[mime],
                "-ss", str(start), "-i", str(path), "-t", str(end-start),
                "-map", "0:v:0", "-vf", "scale=640:360:force_original_aspect_ratio=decrease:force_divisible_by=2,fps=24",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-threads", "1",
                "-b:v", "800k", "-maxrate", "1000k", "-bufsize", "2000k",
                "-map_metadata", "-1", "-map_chapters", "-1"]
        args += ["-map", "0:a:0?", "-c:a", "aac", "-b:a", "96k"] if audio else ["-an"]
        args += ["-movflags", "+faststart", "-f", "mp4", str(target)]
        try:
            subprocess.run(args, check=True, timeout=45, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with target.open("rb") as stream:
                data = stream.read(MAX_PREVIEW_BYTES + 1)
            if not 0 < len(data) <= MAX_PREVIEW_BYTES:
                raise ValueError("Invalid preview size")
            verified = validate_video(target, "video/mp4")
            if verified["duration"] > end-start+0.25 or verified["width"] > 640 or verified["height"] > 360:
                raise ValueError("Preview output exceeds limits")
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("Preview generation failed") from exc
    return {"preview_bytes": data, "content_type": "video/mp4", "start": start,
            "end": end, "audio_requested": audio, "metadata": verified}

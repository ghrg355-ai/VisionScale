"""Bounded transcoding for trusted, network-disabled isolated workers only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from backend.services.media_video_validation import validate_video, MAX_BYTES
from .processing_contract import validate_request


def process_video(data, mime, request, *, quality=23, audio=True):
    spec = validate_request(request)
    if spec["kind"] != "video" or mime not in ("video/mp4", "video/webm") or type(data) is not bytes or not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Invalid video input")
    if type(quality) is not int or not 18 <= quality <= 40 or type(audio) is not bool:
        raise ValueError("Invalid encoder settings")
    w, h = spec["width"], spec["height"]
    if w % 2 or h % 2:
        raise ValueError("Video dimensions must be even")
    fmt = spec["format"]
    with TemporaryDirectory() as directory:
        src = Path(directory) / "input"
        out = Path(directory) / ("output." + fmt)
        src.write_bytes(data)
        before = validate_video(src, mime)
        old = (before["width"], before["height"])
        if spec["operation"] in ("compress", "metadata_strip", "convert") and (w,h) != old:
            raise ValueError("Operation must preserve dimensions")
        if spec["operation"] == "upscale" and (w < old[0] or h < old[1] or (w,h) == old):
            raise ValueError("Upscale requires larger dimensions")
        filters = f"scale={w}:{h}:flags=lanczos,setsar=1"
        if spec["operation"] == "restore":
            filters += ",hqdn3d,unsharp=5:5:0.5:5:5:0.0"
        args = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                "-threads", "1", "-f", mime.split("/")[1], "-i", str(src), "-map", "0:v:0",
                "-filter_threads", "1", "-vf", filters, "-pix_fmt", "yuv420p", "-threads", "1",
                "-map_metadata", "-1", "-map_chapters", "-1", "-sn", "-dn"]
        if fmt == "mp4":
            args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(quality)]
        else:
            args += ["-c:v", "libvpx-vp9", "-deadline", "good", "-cpu-used", "4", "-b:v", "0", "-crf", str(quality)]
        args += ["-map", "0:a:0?", "-c:a", "aac" if fmt == "mp4" else "libopus", "-b:a", "96k"] if audio else ["-an"]
        args += ["-fs", str(MAX_BYTES), "-f", fmt, str(out)]
        try:
            subprocess.run(args, check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with out.open("rb") as stream:
                result = stream.read(MAX_BYTES + 1)
            if not 0 < len(result) < MAX_BYTES:
                raise ValueError("Video output exceeds byte limit")
            after = validate_video(out, "video/" + fmt)
            if (after["width"], after["height"]) != (w,h) or abs(after["duration"]-before["duration"]) > 0.15:
                raise ValueError("Video output does not match request")
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("Video processing failed") from exc
    return {"data": result, "format": fmt, "metadata": after, "input_bytes": len(data), "output_bytes": len(result)}

"""Independent media verification primitive; run in a separate isolated decoder."""
from hashlib import sha256
from io import BytesIO
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from backend.services.media_signature import screen_signature
from backend.services.media_image_validation import validate_image
from backend.services.media_video_validation import validate_video
from .processing_contract import validate_request


def verify_output(data, request, *, source_duration=None):
    spec = validate_request(request)
    image = spec["kind"] == "image"
    limit = (32 if image else 64) * 1024 * 1024
    if type(data) is not bytes or not 0 < len(data) <= limit:
        raise ValueError("Invalid output size")
    if image:
        if source_duration is not None:
            raise ValueError("Unexpected duration")
    elif type(source_duration) not in (int, float) or not 0 < source_duration <= 120 or not math.isfinite(source_duration):
        raise ValueError("Trusted source duration required")
    mime = spec["kind"] + "/" + spec["format"]
    screen_signature(BytesIO(data), mime)
    if image:
        details = validate_image(BytesIO(data), mime)
    else:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "output"
            path.write_bytes(data)
            details = validate_video(path, mime)
        if abs(details["duration"] - source_duration) > 0.15:
            raise ValueError("Output duration mismatch")
        if details["codec"] != {"mp4": "h264", "webm": "vp9"}[spec["format"]]:
            raise ValueError("Output codec mismatch")
    if (details["width"], details["height"]) != (spec["width"], spec["height"]):
        raise ValueError("Output dimensions mismatch")
    return dict(details, mime=mime, sha256=sha256(data).hexdigest(), size=len(data))

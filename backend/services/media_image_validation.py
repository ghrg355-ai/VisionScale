"""Image validation for isolated workers; does not sanitize or publish files."""
from PIL import Image
from backend.services.media_signature import screen_signature

FORMATS = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}
MAX_PIXELS = 20_000_000
MAX_SIDE = 12000

def validate_image(stream, mime):
    if mime not in FORMATS:
        raise ValueError("Unsupported image type")
    position = stream.tell()
    try:
        screen_signature(stream, mime)
        stream.seek(0)
        with Image.open(stream) as image:
            if image.format != FORMATS[mime]:
                raise ValueError("Image format mismatch")
            width, height = image.size
            if not (0 < width <= MAX_SIDE and 0 < height <= MAX_SIDE and width * height <= MAX_PIXELS):
                raise ValueError("Image dimensions exceed limits")
            if getattr(image, "n_frames", 1) != 1:
                raise ValueError("Animated images not supported")
            image.verify()
        stream.seek(0)
        with Image.open(stream) as image:
            image.load()
        return {"width": width, "height": height, "content_type": mime}
    except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("Invalid image") from exc
    finally:
        stream.seek(position)

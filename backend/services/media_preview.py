"""Generate previews inside an isolated worker; never expose original remote URLs."""
from io import BytesIO
from PIL import Image, ImageOps
from backend.services.media_image_validation import validate_image

def image_preview(stream, mime):
    metadata = validate_image(stream, mime)
    position = stream.tell()
    try:
        stream.seek(0)
        with Image.open(stream) as source:
            image = ImageOps.exif_transpose(source).convert("RGBA")
            image.thumbnail((480, 480), Image.Resampling.LANCZOS)
            clean = Image.new("RGB", image.size, "white")
            clean.paste(image, mask=image.getchannel("A"))
            output = BytesIO()
            clean.save(output, format="JPEG", quality=80)
            if output.tell() > 512 * 1024:
                raise ValueError("Preview exceeds limit")
            return {**metadata, "preview_width": clean.width,
                    "preview_height": clean.height, "preview_type": "image/jpeg",
                    "preview_bytes": output.getvalue()}
    finally:
        stream.seek(position)

"""Bounded classical image engine for a trusted isolated worker, not an HTTP handler."""
from io import BytesIO
from PIL import Image, ImageOps, ImageFilter, ImageChops, ImageStat
from .processing_contract import MAX_PIXELS, validate_request

MAX_BYTES = 32 * 1024 * 1024
FORMATS = {"png": "PNG", "jpeg": "JPEG", "webp": "WEBP"}

class BoundedOutput(BytesIO):
    def write(self, data):
        if self.tell() + len(data) > MAX_BYTES:
            raise ValueError("Image output exceeds byte limit")
        return super().write(data)

def _open(data):
    if type(data) is not bytes or not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Invalid image size")
    try:
        with Image.open(BytesIO(data)) as source:
            w, h = source.size
            if source.format not in FORMATS.values() or not (0 < w <= 12000 and 0 < h <= 12000 and w*h <= MAX_PIXELS) or getattr(source, "n_frames", 1) != 1:
                raise ValueError("Unsupported image or dimensions")
            source.load()
            metadata = {"format": source.format, "width": w, "height": h,
                        "has_exif": bool(source.getexif()), "has_icc": bool(source.info.get("icc_profile"))}
            oriented = ImageOps.exif_transpose(source).convert("RGBA")
            clean = Image.new("RGBA", oriented.size)
            clean.paste(oriented)
            return clean, metadata
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid image") from exc

def inspect_image(data):
    return _open(data)[1]

def process_image(data, request, *, quality=85, background_rgb=None, tolerance=0):
    spec = validate_request(request)
    if spec["kind"] != "image" or type(quality) is not int or not 1 <= quality <= 100:
        raise ValueError("Invalid image settings")
    op = spec["operation"]
    if op == "background_remove":
        if spec["format"] == "jpeg" or type(background_rgb) not in (tuple, list) or len(background_rgb) != 3 or any(type(c) is not int or not 0 <= c <= 255 for c in background_rgb) or type(tolerance) is not int or not 0 <= tolerance <= 64:
            raise ValueError("Explicit background key and transparent format required")
    elif background_rgb is not None or tolerance != 0:
        raise ValueError("Unexpected background options")
    image, _ = _open(data)
    size = (spec["width"], spec["height"])
    if op in ("compress", "metadata_strip") and size != image.size:
        raise ValueError("Operation must preserve dimensions")
    if op == "upscale" and (size[0] < image.width or size[1] < image.height or size == image.size):
        raise ValueError("Upscale requires larger dimensions")
    image = image.resize(size, Image.Resampling.LANCZOS)
    if op == "restore":
        alpha = image.getchannel("A")
        image = image.convert("RGB").filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.UnsharpMask(radius=1, percent=100, threshold=3)).convert("RGBA")
        image.putalpha(alpha)
    elif op == "color_correct":
        alpha = image.getchannel("A")
        image = ImageOps.autocontrast(image.convert("RGB"), cutoff=1).convert("RGBA")
        image.putalpha(alpha)
    elif op == "background_remove":
        masks = [c.point([255 if abs(i-k) <= tolerance else 0 for i in range(256)]) for c,k in zip(image.split()[:3], background_rgb)]
        match = ImageChops.multiply(ImageChops.multiply(masks[0], masks[1]), masks[2])
        image.putalpha(ImageChops.multiply(image.getchannel("A"), ImageOps.invert(match)))
    fmt = FORMATS[spec["format"]]
    if fmt == "JPEG":
        white = Image.new("RGB", size, "white")
        white.paste(image, mask=image.getchannel("A"))
        image = white
    output = BoundedOutput()
    options = {"quality": quality} if fmt in ("JPEG", "WEBP") else {"compress_level": 9}
    image.save(output, format=fmt, **options)
    encoded = output.getvalue()
    decoded, _ = _open(encoded)
    if decoded.size != size:
        raise ValueError("Invalid output dimensions")
    reference = image.convert("RGBA")
    error = sum(ImageStat.Stat(ImageChops.difference(reference, decoded)).mean) / 4
    return {"data": encoded, "format": spec["format"], "width": size[0], "height": size[1],
            "input_bytes": len(data), "output_bytes": len(encoded), "encoding_mae": error}

"""Controlled PNG text metadata replacement in a trusted isolated worker."""
from io import BytesIO
from PIL import Image, PngImagePlugin

MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 20_000_000
FIELDS = {"title": "Title", "description": "Description", "copyright": "Copyright", "author": "Author"}


def _read_png(data):
    if type(data) is not bytes or not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Invalid PNG size")
    try:
        with Image.open(BytesIO(data)) as source:
            w, h = source.size
            if source.format != "PNG" or not (0 < w <= 12000 and 0 < h <= 12000 and w*h <= MAX_PIXELS) or getattr(source, "n_frames", 1) != 1:
                raise ValueError("Unsupported PNG or dimensions")
            source.load()
            if source.mode not in ("RGB", "RGBA") or source.info.get("icc_profile") or source.getexif() or any(k in source.info for k in ("gamma", "srgb", "chromaticity", "transparency")):
                raise ValueError("PNG requires normalization before metadata editing")
            metadata = {k: str(source.text[v]) for k,v in FIELDS.items() if isinstance(source.text.get(v), str)}
            clean = Image.new(source.mode, source.size)
            clean.paste(source)
            return clean, metadata
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid PNG") from exc


class _Output(BytesIO):
    def write(self, data):
        if self.tell() + len(data) > MAX_BYTES:
            raise ValueError("PNG output exceeds limit")
        return super().write(data)


def inspect_png_text(data):
    image, fields = _read_png(data)
    return {"width": image.width, "height": image.height, "fields": fields}


def replace_png_text(data, fields):
    if type(fields) is not dict or any(type(k) is not str or k not in FIELDS for k in fields):
        raise ValueError("Unsupported metadata fields")
    if any(type(v) is not str or len(v) > 1024 or any(ord(c) < 32 and c not in "\n\t" for c in v) or any(0xD800 <= ord(c) <= 0xDFFF for c in v) for v in fields.values()):
        raise ValueError("Invalid metadata value")
    image, _ = _read_png(data)
    info = PngImagePlugin.PngInfo()
    for key, value in fields.items():
        info.add_itxt(FIELDS[key], value)
    out = _Output()
    image.save(out, format="PNG", pnginfo=info)
    result = out.getvalue()
    verified, actual = _read_png(result)
    if verified.size != image.size or verified.mode != image.mode or verified.tobytes() != image.tobytes() or actual != fields:
        raise ValueError("Metadata output verification failed")
    return result

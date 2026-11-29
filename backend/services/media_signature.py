"""Preliminary signature screening, not full decoder validation."""
def screen_signature(stream, mime):
    position = stream.tell()
    try:
        stream.seek(0)
        head = stream.read(64)
    finally:
        stream.seek(position)
    checks = {
        "image/png": head.startswith(b"\x89PNG\r\n\x1a\n") and head[12:16] == b"IHDR",
        "image/jpeg": head.startswith(b"\xff\xd8\xff"),
        "image/webp": head[:4] == b"RIFF" and head[8:12] == b"WEBP" and head[12:16] in (b"VP8 ", b"VP8L", b"VP8X"),
        "video/mp4": len(head) >= 16 and head[4:8] == b"ftyp" and int.from_bytes(head[:4], "big") >= 16,
        "video/webm": head.startswith(b"\x1a\x45\xdf\xa3"),
    }
    if not checks.get(mime, False):
        raise ValueError("Media signature mismatch")
    return mime

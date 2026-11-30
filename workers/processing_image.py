"""One-shot image worker. Invoke in a resource-limited, network-disabled container."""
import json
import sys
from io import BytesIO
from backend.services.media_image_validation import validate_image
from multimedia.image_processing import process_image, MAX_BYTES
from multimedia.processing_contract import validate_request
from multimedia.processing_verification import verify_output

MAX_HEADER = 4096
MAX_SOURCE = 5 * 1024 * 1024


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate request key")
        obj[key] = value
    return obj


def frame(header, data):
    raw = json.dumps(header, allow_nan=False).encode()
    if not 0 < len(raw) <= MAX_HEADER or type(data) is not bytes:
        raise ValueError("Invalid frame")
    return len(raw).to_bytes(4, "big") + raw + data


def run(mode, stream):
    if mode not in ("transform", "verify"):
        raise ValueError("Unsupported worker mode")
    length = int.from_bytes(stream.read(4), "big")
    if not 0 < length <= MAX_HEADER:
        raise ValueError("Invalid header size")
    header = json.loads(stream.read(length), object_pairs_hook=_unique)
    if type(header) is not dict or set(header) != {"mime", "request"}:
        raise ValueError("Invalid header")
    spec = validate_request(header["request"])
    if spec["kind"] != "image" or spec["operation"] == "background_remove":
        raise ValueError("Unsupported image operation")
    limit = MAX_SOURCE if mode == "transform" else MAX_BYTES
    data = stream.read(limit + 1)
    if not 0 < len(data) <= limit:
        raise ValueError("Invalid media size")
    if mode == "transform":
        if header["mime"] not in ("image/png", "image/jpeg"):
            raise ValueError("Unsupported source type")
        validate_image(BytesIO(data), header["mime"])
        return process_image(data, header["request"])["data"]
    if header["mime"] != "image/" + spec["format"]:
        raise ValueError("Output type mismatch")
    return json.dumps(verify_output(data, header["request"]), allow_nan=False).encode()


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("Worker mode required")
        sys.stdout.buffer.write(run(sys.argv[1], sys.stdin.buffer))
    except Exception:
        sys.exit(1)

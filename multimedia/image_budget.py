"""Finite quality search for an isolated image processing worker."""
from .image_processing import process_image, MAX_BYTES
from .processing_contract import validate_request


def compress_to_budget(data, request, target_bytes):
    spec = validate_request(request)
    if spec["kind"] != "image" or spec["operation"] != "compress" or spec["format"] not in ("jpeg", "webp", "png"):
        raise ValueError("Compression request required")
    if type(target_bytes) is not int or not 1 <= target_bytes <= MAX_BYTES:
        raise ValueError("Invalid target size")
    qualities = (95, 85, 75, 60, 45, 30, 15) if spec["format"] != "png" else (85,)
    for quality in qualities:
        result = process_image(data, request, quality=quality)
        if result["output_bytes"] <= target_bytes:
            return dict(result, target_bytes=target_bytes, target_met=True, quality_setting=quality if spec["format"] != "png" else None)
    raise ValueError("Target size not achievable with supported settings")

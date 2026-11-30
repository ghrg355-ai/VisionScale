"""Part 21 processing request contract; validation only, never execution authority."""
OPERATIONS = {
    "image": ("resize", "upscale", "compress", "restore", "color_correct", "background_remove", "metadata_strip"),
    "video": ("resize", "upscale", "compress", "restore", "convert", "metadata_strip"),
}
FORMATS = {"image": ("png", "jpeg", "webp"), "video": ("mp4", "webm")}
MAX_PIXELS = 20_000_000

def validate_request(request):
    if type(request) is not dict or set(request) != {"kind", "operation", "format", "width", "height"}:
        raise ValueError("Invalid processing request fields")
    kind = request["kind"]
    if type(kind) is not str or kind not in OPERATIONS:
        raise ValueError("Unsupported media kind")
    if type(request["operation"]) is not str or request["operation"] not in OPERATIONS[kind]:
        raise ValueError("Unsupported operation")
    if type(request["format"]) is not str or request["format"] not in FORMATS[kind]:
        raise ValueError("Unsupported output format")
    w, h = request["width"], request["height"]
    if type(w) is not int or type(h) is not int or not (1 <= w <= 12000 and 1 <= h <= 12000 and w*h <= MAX_PIXELS):
        raise ValueError("Output dimensions exceed limits")
    if kind == "video" and (w > 3840 or h > 2160):
        raise ValueError("Video dimensions exceed limits")
    return dict(request, execution_authorized=False)

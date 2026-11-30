from io import BytesIO
import pytest
from PIL import Image
from multimedia.image_processing import process_image, inspect_image


def sample():
    image = Image.new("RGB", (12, 8), "green")
    image.putpixel((2, 2), (255, 0, 0))
    output = BytesIO()
    exif = image.getexif()
    exif[270] = "private description"
    image.save(output, format="PNG", exif=exif)
    return output.getvalue()


def request(op, fmt="png", w=12, h=8):
    return dict(kind="image", operation=op, format=fmt, width=w, height=h)

@pytest.mark.parametrize("op", ["resize", "upscale", "restore", "color_correct"])
def test_transform(op):
    result = process_image(sample(), request(op, w=24, h=16))
    assert (result["width"], result["height"]) == (24, 16)
    assert inspect_image(result["data"])["width"] == 24
    assert result["encoding_mae"] == 0

@pytest.mark.parametrize("fmt", ["png", "jpeg", "webp"])
def test_encode_and_strip_metadata(fmt):
    data = sample()
    assert inspect_image(data)["has_exif"]
    result = process_image(data, request("compress", fmt), quality=60)
    assert not inspect_image(result["data"])["has_exif"]
    assert result["output_bytes"] == len(result["data"])
    assert result["encoding_mae"] >= 0


def test_metadata_strip():
    assert not inspect_image(process_image(sample(), request("metadata_strip"))["data"])["has_exif"]


def test_explicit_key():
    result = process_image(sample(), request("background_remove"), background_rgb=(0,128,0))
    with Image.open(BytesIO(result["data"])) as image:
        assert image.getpixel((0,0))[3] == 0
        assert image.getpixel((2,2))[3] == 255

@pytest.mark.parametrize("op,options", [("background_remove", {}), ("resize", {"quality": True}), ("resize", {"background_rgb": (0,0,0)})])
def test_invalid_settings(op, options):
    with pytest.raises(ValueError):
        process_image(sample(), request(op), **options)


def test_malformed_image():
    with pytest.raises(ValueError):
        process_image(b"not an image", request("resize"))


def test_reject_non_upscale():
    with pytest.raises(ValueError):
        process_image(sample(), request("upscale", w=6,h=4))


def test_compression_preserves_dimensions():
    with pytest.raises(ValueError):
        process_image(sample(), request("compress", w=6,h=4))

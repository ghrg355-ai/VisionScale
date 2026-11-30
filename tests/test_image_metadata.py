from io import BytesIO
import pytest
from PIL import Image, PngImagePlugin
from multimedia.image_metadata import inspect_png_text, replace_png_text


def sample(mode="RGBA", fmt="PNG", **opts):
    im = Image.new(mode, (8, 4))
    im.putpixel((1, 1), (20, 40, 60, 80) if mode == "RGBA" else (20, 40, 60))
    out = BytesIO()
    im.save(out, format=fmt, **opts)
    return out.getvalue()


@pytest.mark.parametrize("mode", ["RGB", "RGBA"])
def test_replace_preserves_pixels_and_removes_unlisted_text(mode):
    info = PngImagePlugin.PngInfo()
    info.add_text("Author", "old")
    info.add_text("Private", "secret")
    original = sample(mode, pnginfo=info)
    fields = {"title": "বাংলা", "copyright": "© 2026"}
    result = replace_png_text(original, fields)
    assert inspect_png_text(result)["fields"] == fields
    with Image.open(BytesIO(original)) as a, Image.open(BytesIO(result)) as b:
        assert a.tobytes() == b.tobytes()
        assert set(b.text) == {"Title", "Copyright"}
    assert inspect_png_text(replace_png_text(result, {}))["fields"] == {}


@pytest.mark.parametrize("fields", [{"gps": "x"}, {"title": 1}, {"title": "a"*1025}, {"title": "a\x00b"}, {"title": "\ud800"}, []])
def test_invalid_fields(fields):
    with pytest.raises(ValueError):
        replace_png_text(sample(), fields)


def test_wrong_format():
    with pytest.raises(ValueError):
        replace_png_text(sample("RGB", "JPEG"), {})


def test_profile_requires_normalization():
    with pytest.raises(ValueError):
        replace_png_text(sample(icc_profile=b"profile"), {})


def test_malformed_input():
    with pytest.raises(ValueError):
        inspect_png_text(b"invalid")

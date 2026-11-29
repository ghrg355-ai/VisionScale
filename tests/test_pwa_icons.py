"""PWA icon delivery and manifest regression tests."""
import io
from PIL import Image
from app import app, _pwa_icon_bytes

def test_pwa_icons_and_manifest():
    client = app.test_client()
    manifest = client.get("/static/shared/pwa/manifest.webmanifest")
    assert manifest.status_code == 200
    import json
    data = json.loads(manifest.data)
    assert data["scope"] == data["start_url"] == "/"
    assert data["display"] == "standalone"
    png_sizes = set()
    for icon in data["icons"]:
        assert icon["src"].startswith("/static/shared/pwa/")
        response = client.get(icon["src"])
        assert response.status_code == 200
        if icon["type"] == "image/png":
            size = int(icon["sizes"].split("x")[0])
            png_sizes.add(size)
            assert response.mimetype == "image/png"
            with Image.open(io.BytesIO(response.data)) as image:
                assert image.format == "PNG"
                assert image.size == (size, size)
                image.verify()
    assert png_sizes == {192, 512}
    apple = client.get("/static/shared/pwa/icon-180.png")
    assert apple.status_code == 200 and apple.mimetype == "image/png"
    with Image.open(io.BytesIO(apple.data)) as image:
        assert image.size == (180, 180)
        image.verify()

def test_pwa_icon_cache_and_invalid_sizes():
    client = app.test_client()
    _pwa_icon_bytes.cache_clear()
    try:
        for size in (180, 192, 512):
            first = client.get(f"/static/shared/pwa/icon-{size}.png")
            second = client.get(f"/static/shared/pwa/icon-{size}.png")
            assert first.status_code == second.status_code == 200
            assert first.data == second.data
        info = _pwa_icon_bytes.cache_info()
        assert info.currsize == 3 and info.hits == 3
        for size in (0, 1, 181, 1024, 999999):
            assert client.get(f"/static/shared/pwa/icon-{size}.png").status_code == 404
        assert _pwa_icon_bytes.cache_info() == info
    finally:
        _pwa_icon_bytes.cache_clear()

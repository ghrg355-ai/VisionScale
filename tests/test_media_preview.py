import io
import unittest
from PIL import Image
from backend.services.media_preview import image_preview

class MediaPreviewTests(unittest.TestCase):
    def test_preview(self):
        stream = io.BytesIO()
        exif = Image.Exif()
        exif[270] = "private description"
        Image.new("RGB", (960, 480), "red").save(stream, format="JPEG", exif=exif)
        stream.seek(3)
        result = image_preview(stream, "image/jpeg")
        self.assertEqual(stream.tell(), 3)
        self.assertEqual((result["width"], result["height"]), (960, 480))
        with Image.open(io.BytesIO(result["preview_bytes"])) as preview:
            self.assertEqual(preview.size, (480, 240))
            self.assertEqual(preview.format, "JPEG")
            self.assertFalse(preview.getexif())

    def test_invalid(self):
        with self.assertRaises(ValueError):
            image_preview(io.BytesIO(b"invalid"), "image/png")

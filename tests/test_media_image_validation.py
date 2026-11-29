import io
import unittest
from unittest.mock import patch
from PIL import Image
from backend.services.media_image_validation import validate_image

class MediaImageValidationTests(unittest.TestCase):
    def make_image(self, fmt):
        stream = io.BytesIO()
        Image.new("RGB", (12, 8), "red").save(stream, format=fmt)
        stream.seek(0)
        return stream

    def test_decodes_supported_images(self):
        for fmt, mime in [("PNG", "image/png"), ("JPEG", "image/jpeg"), ("WEBP", "image/webp")]:
            with self.subTest(fmt=fmt):
                stream = self.make_image(fmt)
                stream.seek(2)
                self.assertEqual(validate_image(stream, mime)["width"], 12)
                self.assertEqual(stream.tell(), 2)

    def test_rejects_mismatch_and_truncation(self):
        with self.assertRaises(ValueError):
            validate_image(self.make_image("PNG"), "image/jpeg")
        with self.assertRaises(ValueError):
            validate_image(io.BytesIO(self.make_image("PNG").getvalue()[:20]), "image/png")

    @patch("backend.services.media_image_validation.MAX_PIXELS", 10)
    def test_pixel_limit(self):
        with self.assertRaises(ValueError):
            validate_image(self.make_image("PNG"), "image/png")

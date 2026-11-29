import io
import unittest
from backend.services.media_signature import screen_signature

class MediaSignatureTests(unittest.TestCase):
    def test_signatures(self):
        for mime, data in [
            ("image/png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"),
            ("image/jpeg", b"\xff\xd8\xff"),
            ("image/webp", b"RIFF\x00\x00\x00\x00WEBPVP8 "),
            ("video/mp4", b"\x00\x00\x00\x10ftypisom0000"),
            ("video/webm", b"\x1a\x45\xdf\xa3"),
        ]:
            with self.subTest(mime=mime):
                stream = io.BytesIO(data)
                stream.seek(1)
                self.assertEqual(screen_signature(stream, mime), mime)
                self.assertEqual(stream.tell(), 1)
                with self.assertRaises(ValueError):
                    screen_signature(io.BytesIO(b"<html>"), mime)

    def test_unknown_type(self):
        with self.assertRaises(ValueError):
            screen_signature(io.BytesIO(b"anything"), "text/html")

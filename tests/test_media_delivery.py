import io
import unittest
from zipfile import ZipFile
from backend.services.media_delivery import prepare_delivery

class MediaDeliveryTests(unittest.TestCase):
    def test_single(self):
        with prepare_delivery([("a", "image.png", io.BytesIO(b"abc"))]) as (name, data):
            self.assertEqual(name, "image.png")
            self.assertEqual(data.read(), b"abc")

    def test_zip(self):
        items = [("a", "../same.png", io.BytesIO(b"a")), ("b", "../same.png", io.BytesIO(b"b"))]
        with prepare_delivery(items) as (name, data):
            self.assertEqual(name, "media.zip")
            with ZipFile(data) as z:
                names = z.namelist()
                self.assertEqual(len(set(names)), 2)
                self.assertTrue(all("/" not in n and "\\" not in n for n in names))
                self.assertEqual([z.read(n) for n in names], [b"a", b"b"])

    def test_limit(self):
        with self.assertRaises(ValueError):
            with prepare_delivery([("a", "a", io.BytesIO(b"ab")), ("b", "b", io.BytesIO(b"cd"))], max_bytes=3):
                self.fail("Oversize delivery accepted")

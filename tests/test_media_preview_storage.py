import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.services.media_preview_storage import PreviewStorage

class PreviewStorageTests(unittest.TestCase):
    def test_owner_expiry_and_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "previews.db"
            storage = PreviewStorage(path)
            with patch("backend.services.media_preview_storage.time.time", return_value=100):
                key = storage.put("user:a","image/jpeg",b"preview")
                self.assertEqual(PreviewStorage(path).get("user:a",key),("image/jpeg",b"preview"))
                with self.assertRaises(LookupError):
                    storage.get("user:b",key)
            with patch("backend.services.media_preview_storage.time.time", return_value=3700):
                with self.assertRaises(LookupError):
                    storage.get("user:a",key)
                self.assertEqual(storage.cleanup(),1)
                self.assertEqual(storage.cleanup(),0)

    @patch("backend.services.media_preview_storage.MAX_OWNER", 5)
    @patch("backend.services.media_preview_storage.MAX_TOTAL", 8)
    def test_quotas(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = PreviewStorage(Path(directory)/"previews.db")
            storage.put("user:a","image/jpeg",b"12345")
            with self.assertRaises(ValueError):
                storage.put("user:a","image/jpeg",b"6")
            with self.assertRaises(ValueError):
                storage.put("user:b","image/jpeg",b"1234")
            storage.put("user:b","image/jpeg",b"123")

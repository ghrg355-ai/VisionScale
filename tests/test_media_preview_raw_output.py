import os
import tempfile
import unittest
from pathlib import Path
from backend.services.media_preview_raw_output import read_raw_preview
from backend.services.media_preview_storage import MAX_ITEM

class RawOutputTests(unittest.TestCase):
    def test_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"preview.bin"
            p.write_bytes(b"abc")
            self.assertEqual(read_raw_preview(root),b"abc")
            p.write_bytes(b"")
            with self.assertRaises(ValueError):
                read_raw_preview(root)
            with p.open("wb") as f:
                f.truncate(MAX_ITEM+1)
            with self.assertRaises(ValueError):
                read_raw_preview(root)
            p.unlink()
            target=root/"target"
            target.write_bytes(b"abc")
            p.symlink_to(target)
            with self.assertRaises(OSError):
                read_raw_preview(root)
            p.unlink()
            os.link(target,p)
            with self.assertRaises(ValueError):
                read_raw_preview(root)
            p.unlink()
            os.mkfifo(p)
            with self.assertRaises(ValueError):
                read_raw_preview(root)

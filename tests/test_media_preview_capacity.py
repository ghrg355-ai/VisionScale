import tempfile
import unittest
from backend.services.media_preview_capacity import preview_slot,PreviewBusy

class CapacityTests(unittest.TestCase):
    def test_saturation(self):
        with tempfile.TemporaryDirectory() as root:
            with preview_slot(root,2),preview_slot(root,2):
                with self.assertRaises(PreviewBusy):
                    with preview_slot(root,2):
                        self.fail("capacity exceeded")
            with preview_slot(root,2):
                pass

    def test_release_on_failure(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(RuntimeError):
                with preview_slot(root,1):
                    raise RuntimeError("failure")
            with preview_slot(root,1):
                pass

    def test_invalid_capacity(self):
        with tempfile.TemporaryDirectory() as root:
            for value in (0,9,True):
                with self.assertRaises(ValueError):
                    with preview_slot(root,value):
                        self.fail("invalid capacity accepted")

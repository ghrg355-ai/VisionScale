import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.services.media_preview_clip import preview_clip

class PreviewClipTests(unittest.TestCase):
    @patch("backend.services.media_preview_clip.subprocess.run")
    @patch("backend.services.media_preview_clip.validate_video")
    def test_clip(self, validate, run):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.mp4"
            path.write_bytes(b"fixture")
            validate.side_effect = [{"duration":30},{"duration":10,"width":640,"height":360}]
            def generate(args, **kwargs):
                Path(args[-1]).write_bytes(b"mock preview")
            run.side_effect = generate
            result = preview_clip(path,"video/mp4",start=2)
            self.assertEqual((result["start"],result["end"]),(2,12))
            self.assertIn("-an",run.call_args.args[0])
            validate.side_effect = None
            validate.return_value = {"duration":30}
            run.reset_mock()
            for kwargs in [{"start":-1},{"end":20},{"audio":"yes"},{"start":float("nan")}]:
                with self.assertRaises(ValueError):
                    preview_clip(path,"video/mp4",**kwargs)
            run.assert_not_called()

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from backend.services.media_video_preview import video_thumbnail

class VideoPreviewTests(unittest.TestCase):
    @patch("backend.services.media_video_preview.subprocess.run")
    @patch("backend.services.media_video_preview.validate_video", return_value={"duration":10,"width":960,"height":480})
    def test_thumbnail(self, validate, run):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "video.mp4"
            path.write_bytes(b"fixture")
            def generate(args, **kwargs):
                Image.new("RGB",(480,240),"red").save(args[-1],"JPEG")
            run.side_effect = generate
            result = video_thumbnail(path,"video/mp4")
            self.assertEqual(result["timestamp"],5)
            self.assertEqual((result["preview_width"],result["preview_height"]),(480,240))
            self.assertTrue(result["preview_bytes"].startswith(b"\xff\xd8"))
            run.reset_mock()
            for timestamp in (-1,10,float("nan"),True):
                with self.assertRaises(ValueError):
                    video_thumbnail(path,"video/mp4",timestamp)
            run.assert_not_called()

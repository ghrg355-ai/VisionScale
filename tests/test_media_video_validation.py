import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import CompletedProcess, CalledProcessError
from backend.services.media_video_validation import validate_video

class MediaVideoValidationTests(unittest.TestCase):
    @patch("backend.services.media_video_validation.subprocess.run")
    def test_probe_and_decode(self, run):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.mp4"
            path.write_bytes(b"fixture")
            data = {"streams":[{"codec_type":"video","codec_name":"h264","width":1920,"height":1080,"avg_frame_rate":"30/1"}],"format":{"duration":"10"}}
            run.side_effect = [CompletedProcess([],0,json.dumps(data).encode()), CompletedProcess([],0)]
            self.assertEqual(validate_video(path,"video/mp4")["fps"],30)
            self.assertEqual(run.call_count,2)
            data["streams"][0]["width"] = 9999
            run.side_effect = [CompletedProcess([],0,json.dumps(data).encode())]
            with self.assertRaises(ValueError):
                validate_video(path,"video/mp4")
            data["streams"][0]["width"] = 1920
            run.side_effect = [CompletedProcess([],0,json.dumps(data).encode()), CalledProcessError(1,["ffmpeg"])]
            with self.assertRaises(ValueError):
                validate_video(path,"video/mp4")

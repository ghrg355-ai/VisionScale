import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from PIL import Image
from backend.services.media_preview_storage import PreviewStorage
from backend.services.media_preview_worker import run_preview_job

class WorkerTests(unittest.TestCase):
    def test_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            staging=root/"staging"
            staging.mkdir()
            storage=PreviewStorage(root/"db")
            key=uuid4().hex
            Image.new("RGB",(32,32)).save(staging/key,format="PNG")
            record={"id":key,"owner":"user:a","mime":"image/png"}
            resolve=lambda owner,source: record
            job={"owner":"user:a","source_id":key,"kind":"thumbnail"}
            result=run_preview_job(storage,staging,job,resolve)
            self.assertEqual(storage.get("user:a",result["preview_id"])[0],"image/jpeg")
            with self.assertRaises(LookupError):
                run_preview_job(storage,staging,{**job,"owner":"user:b"},resolve)
            with self.assertRaises(ValueError):
                run_preview_job(storage,staging,{**job,"source_id":"../db"},resolve)
            (staging/key).unlink()
            (staging/key).symlink_to(root/"db")
            with self.assertRaises(ValueError):
                run_preview_job(storage,staging,job,resolve)

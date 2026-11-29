import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from io import BytesIO
from PIL import Image
from backend.services.media_preview_private_dispatch import private_dispatch
from backend.services.media_preview_storage import PreviewStorage

MODULE="backend.services.media_preview_private_dispatch"

def decode_fixture(data,mime,**kwargs):
    from backend.services.media_image_validation import validate_image
    from backend.services.media_video_validation import validate_video
    if mime=="image/jpeg":
        validate_image(BytesIO(data),mime)
    else:
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"preview.mp4"
            path.write_bytes(data)
            validate_video(path,mime)


class PrivateDispatchTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.staging=root/"staging"
        self.jobs=root/"jobs"
        self.staging.mkdir()
        self.jobs.mkdir()
        self.key="0123456789abcdef0123456789abcdef"
        (self.staging/self.key).write_bytes(b"source")
        self.storage=PreviewStorage(root/"shared.db")
        self.job={"owner":"user:1","source_id":self.key,"kind":"thumbnail"}
        self.record={"owner":"user:1","id":self.key,"mime":"image/png"}
        buf=BytesIO()
        Image.new("RGB",(10,10)).save(buf,"JPEG")
        self.data=buf.getvalue()

    def invoke(self,owner="user:1",data=None):
        def worker(job,resolver,inputs,outputs,**kwargs):
            self.assertEqual(list(inputs.iterdir()),[inputs/self.key])
            self.assertTrue(kwargs["raw"])
            if owner!=job["owner"]:
                raise ValueError("Worker owner mismatch")
            (outputs/"preview.bin").write_bytes(self.data if data is None else data)
            key=self.key
            return {"preview_id":key,"content_type":"image/jpeg","metadata":{}}
        with patch(MODULE+".os.getuid",return_value=10001),patch(MODULE+".dispatch_preview",side_effect=worker),patch(MODULE+".verify_preview",side_effect=decode_fixture):
            return private_dispatch(self.job,lambda a,b:self.record,self.staging,self.jobs,self.storage,image="test")

    def test_import(self):
        result=self.invoke()
        self.assertEqual(self.storage.get("user:1",result["preview_id"]),("image/jpeg",self.data))
        with self.assertRaises(LookupError):
            self.storage.get("user:2",result["preview_id"])
        self.assertEqual(list(self.jobs.glob("preview-*")),[])

    def test_wrong_owner(self):
        with self.assertRaises(ValueError):
            self.invoke(owner="user:2")
        self.assertEqual(list(self.jobs.glob("preview-*")),[])

    def test_wrong_signature(self):
        with self.assertRaises(ValueError):
            self.invoke(data=b"not media")
        self.assertEqual(list(self.jobs.glob("preview-*")),[])

    def test_wrong_host_uid(self):
        with patch(MODULE+".os.getuid",return_value=12345):
            with self.assertRaises(RuntimeError):
                private_dispatch(self.job,lambda a,b:self.record,self.staging,self.jobs,self.storage,image="test")

    def test_corrupt_jpeg(self):
        with self.assertRaises(Exception) as caught:
            self.invoke(data=bytes.fromhex("ffd8ff")+b"invalid")
        self.assertIsInstance(caught.exception,(ValueError,OSError))
        self.assertEqual(list(self.jobs.glob("preview-*")),[])

    def test_capacity_gate(self):
        from backend.services.media_preview_capacity import preview_slot,PreviewBusy
        with preview_slot(self.jobs,2),preview_slot(self.jobs,2):
            with self.assertRaises(PreviewBusy):
                self.invoke()
        self.assertEqual(list(self.jobs.glob("preview-*")),[])

    def test_video_import(self):
        import subprocess
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"fixture.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=size=160x120:rate=24","-t","1","-c:v","libx264","-pix_fmt","yuv420p",str(path)],check=True,timeout=30)
            data=path.read_bytes()
        self.job["kind"]="clip"
        self.record["mime"]="video/mp4"
        def run(data):
            def worker(job,resolver,inputs,outputs,**kwargs):
                self.assertTrue(kwargs["raw"])
                (outputs/"preview.bin").write_bytes(data)
                key=self.key
                return {"preview_id":key,"content_type":"video/mp4","metadata":{}}
            with patch(MODULE+".os.getuid",return_value=10001),patch(MODULE+".dispatch_preview",side_effect=worker),patch(MODULE+".verify_preview",side_effect=decode_fixture):
                return private_dispatch(self.job,lambda a,b:self.record,self.staging,self.jobs,self.storage,image="test")
        result=run(data)
        self.assertEqual(self.storage.get("user:1",result["preview_id"]),("video/mp4",data))
        with self.assertRaises(ValueError):
            run(data[:32])
        self.assertEqual(list(self.jobs.glob("preview-*")),[])

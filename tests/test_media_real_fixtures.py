import subprocess
import tempfile
import unittest
from pathlib import Path
from io import BytesIO
from PIL import Image
from backend.services.media_preview_pipeline import create_preview
from backend.services.media_preview_storage import PreviewStorage

class RealMediaFixtures(unittest.TestCase):
    def test_real_media(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            storage=PreviewStorage(root/"previews.db")
            for ext,mime in [("png","image/png"),("jpeg","image/jpeg"),("webp","image/webp")]:
                with self.subTest(ext=ext):
                    path=root/("source."+ext)
                    Image.new("RGB",(64,32),"blue").save(path)
                    result=create_preview(storage,"user:a",path,mime)
                    content_type,data=storage.get("user:a",result["preview_id"])
                    self.assertEqual(content_type,"image/jpeg")
                    with Image.open(BytesIO(data)) as image:
                        image.load()
                        self.assertEqual(image.size,(64,32))
            for ext,codec in [("mp4","libx264"),("webm","libvpx-vp9")]:
                with self.subTest(ext=ext):
                    path=root/("source."+ext)
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=c=blue:s=64x48:r=24","-t","2","-c:v",codec,"-threads","1","-pix_fmt","yuv420p",str(path)],check=True,timeout=30)
                    for kind in ("thumbnail","clip"):
                        result=create_preview(storage,"user:a",path,"video/"+ext,kind=kind)
                        mime,data=storage.get("user:a",result["preview_id"])
                        self.assertEqual(mime,"image/jpeg" if kind=="thumbnail" else "video/mp4")
                        self.assertGreater(len(data),0)
                        with self.assertRaises(LookupError):
                            storage.get("user:b",result["preview_id"])

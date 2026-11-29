import tempfile
import unittest
from pathlib import Path
from flask import Flask
from PIL import Image
from backend.controllers.media_public_session import public_sessions
from backend.controllers.media_preview import create_preview_blueprint
from backend.services.media_preview_storage import PreviewStorage
from backend.services.media_preview_pipeline import create_preview

class PreviewIntegrationTests(unittest.TestCase):
    def test_public_pipeline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            storage = PreviewStorage(root/"preview.db")
            app = Flask(__name__)
            sessions, owner = public_sessions("test-secret-"*4, secure=False)
            app.register_blueprint(sessions)
            app.register_blueprint(create_preview_blueprint(storage,owner))
            a,b = app.test_client(),app.test_client()
            self.assertEqual(a.post("/api/media/session").status_code,403)
            for client in (a,b):
                self.assertEqual(client.post("/api/media/session",headers={"X-Vision-Request":"1"}).status_code,200)
            token = a.get_cookie("vision_media_session",path="/api/media").value
            path = root/"image.png"
            Image.new("RGB",(32,16),"red").save(path)
            with app.test_request_context("/api/media",headers={"Cookie":"vision_media_session="+token}):
                result = create_preview(storage,owner(),path,"image/png")
            url = "/api/media/previews/"+result["preview_id"]
            self.assertEqual(a.get(url).status_code,200)
            self.assertEqual(b.get(url).status_code,404)
            self.assertEqual(app.test_client().get(url).status_code,401)
            b.set_cookie("vision_media_session",token+"tampered",path="/api/media")
            self.assertEqual(b.get(url).status_code,401)

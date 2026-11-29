import tempfile
import unittest
from pathlib import Path
from flask import Flask
from backend.controllers.media_preview import create_preview_blueprint
from backend.services.media_preview_storage import PreviewStorage

class PreviewApiTests(unittest.TestCase):
    def test_access(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = PreviewStorage(Path(directory)/"preview.db")
            key = storage.put("user:a","image/jpeg",b"fixture")
            identity = ["user:a"]
            app = Flask(__name__)
            app.register_blueprint(create_preview_blueprint(storage,lambda: identity[0]))
            client = app.test_client()
            url = "/api/media/previews/"+key
            response = client.get(url)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.data,b"fixture")
            self.assertEqual(response.headers["Cache-Control"],"private, no-store")
            identity[0] = "user:b"
            self.assertEqual(client.get(url+"?owner=user:a").status_code,404)
            self.assertEqual(client.get("/api/media/previews/invalid").status_code,404)
            identity[0] = None
            self.assertEqual(client.get(url).status_code,401)

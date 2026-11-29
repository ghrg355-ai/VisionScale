"""Integration checks for the modular application."""
import ast
import importlib
import os
from pathlib import Path
import re
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app, db

ROOT = Path(__file__).resolve().parents[2]
H = {"X-Vision-Request": "1"}
class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, {"VISION_DB": self.tmp.name+"/test.db", "VISION_LOCAL_HTTP":"1"})
        env.start()
        self.addCleanup(env.stop)
        self.client = app.test_client()
        with closing(db()) as con, con:
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
        self.assertEqual(self.client.post("/api/auth/login",json={"username":"admin","password":"test-password-123"},headers=H).status_code,200)

    def test_package_imports(self):
        for package in ("private_ai","backend","automation","multimedia","security"):
            for path in (ROOT/package).rglob("*.py"):
                name = ".".join(path.relative_to(ROOT).with_suffix("").parts)
                if name.endswith(".__init__"):
                    name = name[:-9]
                with self.subTest(module=name):
                    importlib.import_module(name)

    def test_frontend_assets(self):
        for page in ("/","/assistant"):
            response = self.client.get(page)
            self.assertEqual(response.status_code,200)
            html = response.get_data(as_text=True)
            assets = re.findall(r'(?:src|href)="(/static/[^"]+)"',html)
            self.assertEqual(len(assets),2)
            for asset in assets:
                with self.subTest(asset=asset):
                    result = self.client.get(asset)
                    self.assertEqual(result.status_code,200)
                    self.assertTrue(result.data)
                    self.assertIn("javascript" if asset.endswith(".js") else "text/css",result.content_type)
            ids = re.findall(r'\bid="([^"]+)"',html)
            self.assertEqual(len(ids),len(set(ids)))

    def test_database_relationships(self):
        with closing(db()) as con:
            self.assertEqual(con.execute("PRAGMA foreign_keys").fetchone()[0],1)
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(),[])
            for table in ("assistant_pins","assistant_intents","assistant_requests","conversation_messages"):
                self.assertTrue(con.execute("PRAGMA foreign_key_list("+table+")").fetchall())

    def test_route_methods(self):
        routes = {}
        for rule in app.url_map.iter_rules():
            routes.setdefault(rule.rule,set()).update(rule.methods)
        for path,methods in {"/api/assistant/pins":{"GET","PATCH"},"/api/assistant/interpret":{"POST"},"/api/assistant/confirm":{"POST"},"/api/assistant/requests":{"GET","POST"},"/api/ai":{"POST"},"/healthz":{"GET"}}.items():
            self.assertTrue(methods <= routes.get(path,set()),path)
        self.assertEqual(self.client.get("/healthz").status_code,200)

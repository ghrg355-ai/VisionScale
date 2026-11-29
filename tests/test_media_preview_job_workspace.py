import os
import tempfile
import unittest
from pathlib import Path
from backend.services.media_preview_job_workspace import job_workspace

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        self.parent=root/"jobs"
        self.staging=root/"staging"
        self.parent.mkdir()
        self.staging.mkdir()
        self.key="0123456789abcdef0123456789abcdef"
        self.source=self.staging/self.key
        self.source.write_bytes(b"media")

    def test_snapshot_and_cleanup(self):
        (self.staging/"other").write_bytes(b"private")
        with job_workspace(self.parent,self.staging,self.key) as (inputs,outputs):
            self.assertEqual(list(inputs.iterdir()),[inputs/self.key])
            self.assertEqual((inputs/self.key).read_bytes(),b"media")
            self.assertEqual((inputs/self.key).stat().st_mode & 0o777,0o444)
            self.assertEqual(outputs.stat().st_mode & 0o777,0o700)
            self.source.write_bytes(b"changed")
            self.assertEqual((inputs/self.key).read_bytes(),b"media")
        self.assertEqual(list(self.parent.iterdir()),[])

    def test_distinct_workspaces(self):
        with job_workspace(self.parent,self.staging,self.key) as (a,b):
            with job_workspace(self.parent,self.staging,self.key) as (c,d):
                self.assertNotEqual(a,c)
                self.assertNotEqual(b,d)
                (b/"result").write_bytes(b"private")
                self.assertEqual(list(d.iterdir()),[])

    def test_cleanup_on_failure(self):
        with self.assertRaises(RuntimeError):
            with job_workspace(self.parent,self.staging,self.key):
                raise RuntimeError("worker failure")
        self.assertEqual(list(self.parent.iterdir()),[])

    def test_symlink(self):
        self.source.unlink()
        self.source.symlink_to("/etc/passwd")
        with self.assertRaises(OSError):
            with job_workspace(self.parent,self.staging,self.key):
                self.fail("symlink accepted")
        self.assertEqual(list(self.parent.iterdir()),[])

    def test_empty_and_oversized(self):
        for size in (0,64*1024*1024+1):
            with self.source.open("wb") as stream:
                stream.truncate(size)
            with self.assertRaises(ValueError):
                with job_workspace(self.parent,self.staging,self.key):
                    self.fail("invalid source accepted")

    def test_fifo(self):
        self.source.unlink()
        os.mkfifo(self.source)
        with self.assertRaises(ValueError):
            with job_workspace(self.parent,self.staging,self.key):
                self.fail("FIFO accepted")

    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            with job_workspace(self.parent,self.staging,"../other"):
                self.fail("invalid ID accepted")

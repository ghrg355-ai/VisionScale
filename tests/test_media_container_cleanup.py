import subprocess
import unittest
from unittest.mock import patch
from backend.services.media_container_cleanup import ensure_removed

class CleanupTests(unittest.TestCase):
    @patch("backend.services.media_container_cleanup.subprocess.run")
    def test_auto_removed(self, run):
        run.side_effect=[subprocess.CompletedProcess([],1),subprocess.CompletedProcess([],0,stdout=b"")]
        ensure_removed("vision-test")
        self.assertEqual(run.call_count,2)
        self.assertTrue(run.call_args.kwargs["check"])
    @patch("backend.services.media_container_cleanup.subprocess.run")
    def test_surviving_container(self, run):
        run.side_effect=[subprocess.CompletedProcess([],1),subprocess.CompletedProcess([],0,stdout=b"vision-test\n")]
        with self.assertRaises(RuntimeError):
            ensure_removed("vision-test")
    @patch("backend.services.media_container_cleanup.subprocess.run")
    def test_daemon_unavailable(self, run):
        run.side_effect=[subprocess.CompletedProcess([],1),subprocess.CalledProcessError(1,"docker")]
        with self.assertRaises(subprocess.CalledProcessError):
            ensure_removed("vision-test")

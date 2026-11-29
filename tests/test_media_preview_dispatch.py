import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.services.media_preview_dispatch import dispatch_preview

class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        self.staging=root/"staging"
        self.output=root/"output"
        self.staging.mkdir()
        self.output.mkdir()
        self.key="0123456789abcdef0123456789abcdef"
        (self.staging/self.key).write_bytes(b"fixture")
        self.job={"owner":"user:1","source_id":self.key,"kind":"thumbnail"}
        self.record={"owner":"user:1","id":self.key,"mime":"image/png"}

    def dispatch(self,record=None,timeout=90):
        return dispatch_preview(self.job,lambda owner,key: self.record if record is None else record,self.staging,self.output,image="vision-preview-ci",timeout=timeout)

    @patch("backend.services.media_preview_dispatch.subprocess.run")
    @patch("backend.services.media_preview_dispatch.bounded_run")
    def test_success_and_cleanup(self,bounded,run):
        bounded.return_value=b'{"preview_id":"0123456789abcdef0123456789abcdef","content_type":"image/jpeg","metadata":{}}'
        run.side_effect=[subprocess.CompletedProcess([],0),subprocess.CompletedProcess([],0,b'')]
        self.assertEqual(self.dispatch(),{"preview_id":self.key,"content_type":"image/jpeg","metadata":{}})
        command=bounded.call_args.args[0]
        self.assertIn("--network",command)
        self.assertEqual(command[command.index("--network")+1],"none")
        self.assertIn("--read-only",command)
        self.assertEqual(bounded.call_args.args[2],90)
        self.assertEqual(json.loads(bounded.call_args.args[1])["record"],self.record)
        self.assertEqual(run.call_args_list[0].args[0],["docker","rm","-f",command[command.index("--name")+1]])

    @patch("backend.services.media_preview_dispatch.subprocess.run")
    @patch("backend.services.media_preview_dispatch.bounded_run")
    def test_timeout_cleanup(self,bounded,run):
        bounded.side_effect=subprocess.TimeoutExpired("docker",1)
        run.side_effect=[subprocess.CompletedProcess([],0),subprocess.CompletedProcess([],0,b'')]
        with self.assertRaises(subprocess.TimeoutExpired):
            self.dispatch(timeout=1)
        self.assertEqual(run.call_count,2)
        self.assertEqual(run.call_args_list[0].args[0][:3],["docker","rm","-f"])

    @patch("backend.services.media_preview_dispatch.subprocess.run")
    def test_cross_owner_rejected(self,run):
        with self.assertRaises(LookupError):
            self.dispatch(record=dict(self.record,owner="user:2"))
        run.assert_not_called()

    @patch("backend.services.media_preview_dispatch.subprocess.run")
    def test_symlink_rejected(self,run):
        source=self.staging/self.key
        source.unlink()
        source.symlink_to(self.output)
        with self.assertRaises(ValueError):
            self.dispatch()
        run.assert_not_called()

    @patch("backend.services.media_preview_dispatch.subprocess.run")
    def test_invalid_deadline(self,run):
        with self.assertRaises(ValueError):
            self.dispatch(timeout=181)
        run.assert_not_called()

    @patch("backend.services.media_preview_dispatch.subprocess.run")
    @patch("backend.services.media_preview_dispatch.bounded_run")
    def test_invalid_response(self,bounded,run):
        bounded.return_value=b'{"id":"unexpected"}'
        run.side_effect=[subprocess.CompletedProcess([],0),subprocess.CompletedProcess([],0,b'')]
        with self.assertRaises(ValueError):
            self.dispatch()
        self.assertEqual(run.call_count,2)

    @patch("backend.services.media_preview_dispatch.subprocess.run")
    @patch("backend.services.media_preview_dispatch.bounded_run")
    def test_cleanup_failure_rejects_success(self,bounded,run):
        bounded.return_value=b'{"preview_id":"0123456789abcdef0123456789abcdef","content_type":"image/jpeg","metadata":{}}'
        run.side_effect=[subprocess.CompletedProcess([],1),subprocess.CompletedProcess([],0,b"remaining")]
        with self.assertRaises(RuntimeError):
            self.dispatch()

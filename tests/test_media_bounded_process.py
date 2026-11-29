import subprocess
import sys
import unittest
from backend.services.media_bounded_process import bounded_run

class BoundedProcessTests(unittest.TestCase):
    def run_code(self,code,payload=b"abc",timeout=5):
        return bounded_run([sys.executable,"-c",code],payload,timeout)
    def test_echo(self):
        self.assertEqual(self.run_code("import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"),b"abc")
    def test_limit(self):
        self.assertEqual(len(self.run_code("print('x'*8192,end='')")),8192)
        with self.assertRaises(ValueError):
            self.run_code("print('x'*1000000)")
    def test_timeout(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.run_code("import time; time.sleep(10)",timeout=0.2)
    def test_failure(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.run_code("raise SystemExit(2)")

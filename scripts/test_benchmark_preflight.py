import struct
import tempfile
import unittest
from pathlib import Path
from benchmark_preflight import EXPECTED, file_type, hardware, sha, validate


def gguf(kind):
    key = b'general.file_type'
    return b'GGUF' + struct.pack('<IQQQ', 3, 1, 1, len(key)) + key + struct.pack('<II', 4, kind)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = dict(base_revision='a'*40, artifact_revision='b'*40,
                             base_repository='fixture', artifact_repository='fixture',
                             license='fixture', review_reference='fixture', models={})
        for key, kind in EXPECTED.items():
            path = self.root / (key + '.gguf')
            path.write_bytes(gguf(kind))
            self.manifest['models'][key] = dict(file=path.name, sha256=sha(path))

    def test_valid(self):
        self.assertTrue(validate(self.manifest, self.root))

    def test_wrong_hash(self):
        self.manifest['models']['q4']['sha256'] = '0'*64
        with self.assertRaises(ValueError):
            validate(self.manifest, self.root)

    def test_wrong_quantization(self):
        path = self.root / 'q4.gguf'
        path.write_bytes(gguf(16))
        self.manifest['models']['q4']['sha256'] = sha(path)
        with self.assertRaises(ValueError):
            validate(self.manifest, self.root)

    def test_path_escape(self):
        self.manifest['models']['q4']['file'] = '../q4.gguf'
        with self.assertRaises(ValueError):
            validate(self.manifest, self.root)

    def test_unpinned(self):
        self.manifest['base_revision'] = 'main'
        with self.assertRaises(ValueError):
            validate(self.manifest, self.root)

    def test_truncated(self):
        path = self.root / 'q4.gguf'
        path.write_bytes(gguf(15)[:-1])
        with self.assertRaises(ValueError):
            file_type(path)

    def test_hardware(self):
        self.assertIn('runtime_present', hardware())


if __name__ == '__main__':
    unittest.main()

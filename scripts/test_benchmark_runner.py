"""Synthetic runner orchestration tests; preflight is mocked, no real inference."""
import hashlib
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import benchmark_local_llm as runner


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        models = {}
        for k in runner.EXPECTED:
            p = root / (k + '.gguf')
            p.write_bytes(k.encode())
            models[k] = {'file': p.name, 'sha256': runner.sha(p)}
        bench = root / 'bench'
        bench.write_bytes(b'fixture executable')
        manifest = root / 'manifest.json'
        manifest.write_text(json.dumps(dict(base_revision='a'*40, artifact_revision='b'*40, review_reference='fixture', models=models)))
        self.a = types.SimpleNamespace(bench=bench, bench_sha256=runner.sha(bench), manifest=manifest,
            manifest_sha256=runner.sha(manifest), model_dir=root, output=root/'result.json', threads=1,
            gpu_layers=0, prompt=16, generation=8, repeats=2, order='q5,q8,q4')
        self.rows = [{'n_prompt':16,'n_gen':0,'avg_ts':12,'samples_ts':[11,13]},
                     {'n_prompt':0,'n_gen':8,'avg_ts':6,'samples_ts':[5,7]}]
        self.preflight = patch.object(runner, 'preflight', return_value=True).start()
        self.addCleanup(patch.stopall)
        patch.object(runner, 'hardware', return_value={}).start()
        self.run = patch.object(runner.subprocess, 'run', return_value=types.SimpleNamespace(stdout=json.dumps(self.rows))).start()

    def test_order_and_report(self):
        result = runner.execute(self.a)
        self.assertEqual(list(result['models']), ['q5','q8','q4'])
        self.assertEqual(json.loads(self.a.output.read_text()), result)
        self.assertEqual(self.run.call_count, 3)
        self.assertEqual(self.preflight.call_count, 2)

    def test_manifest_mismatch(self):
        self.a.manifest_sha256 = '0'*64
        with self.assertRaises(ValueError): runner.execute(self.a)
        self.run.assert_not_called()

    def test_executable_mismatch(self):
        self.a.bench_sha256 = '0'*64
        with self.assertRaises(ValueError): runner.execute(self.a)
        self.run.assert_not_called()

    def test_preflight_failure(self):
        self.preflight.side_effect = ValueError('bad manifest')
        with self.assertRaises(ValueError): runner.execute(self.a)
        self.run.assert_not_called()

    def test_bad_samples(self):
        self.rows[0]['samples_ts'] = [True, 13]
        self.run.return_value.stdout = json.dumps(self.rows)
        with self.assertRaises(ValueError): runner.execute(self.a)
        self.assertFalse(self.a.output.exists())

    def test_late_failure(self):
        self.run.side_effect = [self.run.return_value, RuntimeError('fixture failure')]
        with self.assertRaises(RuntimeError): runner.execute(self.a)
        self.assertFalse(self.a.output.exists())

    def test_no_overwrite(self):
        self.a.output.write_text('existing')
        with self.assertRaises(FileExistsError): runner.execute(self.a)
        self.assertEqual(self.a.output.read_text(), 'existing')
        self.run.assert_not_called()

    def test_publish_collision(self):
        self.a.output.write_text('existing')
        with self.assertRaises(FileExistsError): runner.publish(self.a.output, {})
        self.assertEqual(self.a.output.read_text(), 'existing')


if __name__ == '__main__':
    unittest.main()

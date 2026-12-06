"""Offline EXP-001 runner. Requires independently reviewed manifest and executable."""
import argparse
import hashlib
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

from benchmark_preflight import EXPECTED, HEX, hardware, sha, validate as preflight

ORDERS = ('q4,q5,q8', 'q5,q8,q4', 'q8,q4,q5', 'q4,q8,q5', 'q5,q4,q8', 'q8,q5,q4')


def validate(rows, prompt, generation, repeats):
    if not isinstance(rows, list) or len(rows) != 2:
        raise ValueError('Expected two benchmark records')
    rates = {}
    for row in rows:
        pair = (row['n_prompt'], row['n_gen'])
        rate = row['avg_ts']
        samples = row['samples_ts']
        if pair in rates or type(rate) not in (int, float) or not math.isfinite(rate) or rate <= 0:
            raise ValueError('Invalid throughput record')
        if not isinstance(samples, list) or len(samples) != repeats or any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in samples):
            raise ValueError('Invalid repetition samples')
        rates[pair] = rate
    if set(rates) != {(prompt, 0), (0, generation)}:
        raise ValueError('Unexpected workload')
    return {'prompt_tokens_per_second': rates[prompt, 0], 'generation_tokens_per_second': rates[0, generation]}


def publish(path, report):
    # Same-directory hard link publishes a complete report without overwriting.
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(report, f, indent=2, allow_nan=False)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.link(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def execute(a):
    if min(a.threads, a.prompt, a.generation, a.repeats) < 1 or a.gpu_layers < 0:
        raise ValueError('Invalid benchmark settings')
    if a.output.exists() or a.output.is_symlink():
        raise FileExistsError(a.output)
    raw = a.manifest.read_bytes()
    if not HEX.fullmatch(a.manifest_sha256) or hashlib.sha256(raw).hexdigest() != a.manifest_sha256:
        raise ValueError('Manifest digest mismatch')
    manifest = json.loads(raw)
    root = a.model_dir.resolve(strict=True)
    preflight(manifest, root)
    bench = a.bench.resolve(strict=True)
    if not bench.is_file() or not HEX.fullmatch(a.bench_sha256) or sha(bench) != a.bench_sha256:
        raise ValueError('Executable digest mismatch')
    models = {k: (root / manifest['models'][k]['file']).resolve(strict=True) for k in EXPECTED}
    result = {'schema': 2, 'manifest_sha256': a.manifest_sha256, 'base_revision_claim': manifest['base_revision'],
              'artifact_revision_claim': manifest['artifact_revision'], 'review_reference_claim': manifest['review_reference'],
              'bench_sha256': a.bench_sha256, 'hardware': hardware(), 'order': a.order.split(','),
              'settings': {'threads': a.threads, 'gpu_layers': a.gpu_layers, 'prompt': a.prompt,
                           'generation': a.generation, 'repeats': a.repeats}, 'models': {}}
    for key in result['order']:
        model = models[key]
        expected = manifest['models'][key]['sha256']
        if sha(model) != expected or sha(bench) != a.bench_sha256:
            raise ValueError('Artifact changed before benchmark')
        cmd = [str(bench), '-m', str(model), '-p', str(a.prompt), '-n', str(a.generation),
               '-t', str(a.threads), '-ngl', str(a.gpu_layers), '-r', str(a.repeats), '-o', 'json']
        run = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=1800)
        rows = json.loads(run.stdout)
        metrics = validate(rows, a.prompt, a.generation, a.repeats)
        if sha(model) != expected or sha(bench) != a.bench_sha256:
            raise ValueError('Artifact changed during benchmark')
        result['models'][key] = {'sha256': expected, 'size_bytes': model.stat().st_size, 'metrics': metrics, 'records': rows}
    preflight(manifest, root)
    if sha(a.manifest) != a.manifest_sha256 or sha(bench) != a.bench_sha256:
        raise ValueError('Manifest or executable changed during run')
    publish(a.output, result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('bench', 'manifest', 'model-dir', 'output'):
        p.add_argument('--' + name, required=True, type=Path)
    for name in ('bench-sha256', 'manifest-sha256'):
        p.add_argument('--' + name, required=True)
    p.add_argument('--threads', required=True, type=int)
    p.add_argument('--gpu-layers', type=int, default=0)
    p.add_argument('--prompt', type=int, default=512)
    p.add_argument('--generation', type=int, default=128)
    p.add_argument('--repeats', type=int, default=5)
    p.add_argument('--order', choices=ORDERS, default=ORDERS[0])
    execute(p.parse_args())
    print('Throughput report written; quality and formal acceptance remain separate.')


if __name__ == '__main__':
    main()

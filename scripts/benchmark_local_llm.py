"""Admin-operated offline EXP-001 throughput benchmark; no downloads."""
import argparse
import hashlib
import json
import math
import platform
import subprocess
from pathlib import Path


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def validate(rows, prompt, generation):
    if not isinstance(rows, list) or len(rows) != 2:
        raise ValueError('Expected two benchmark records')
    seen = set()
    for row in rows:
        pair = (row['n_prompt'], row['n_gen'])
        rate = row['avg_ts']
        if pair in seen or not isinstance(rate, (int, float)) or not math.isfinite(rate) or rate <= 0:
            raise ValueError('Invalid throughput record')
        seen.add(pair)
    if seen != {(prompt, 0), (0, generation)}:
        raise ValueError('Unexpected workload')
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bench', required=True, type=Path)
    for name in ('q4', 'q5', 'q8'):
        p.add_argument('--' + name, required=True, type=Path)
    p.add_argument('--base-revision', required=True)
    p.add_argument('--threads', required=True, type=int)
    p.add_argument('--gpu-layers', type=int, default=0)
    p.add_argument('--prompt', type=int, default=512)
    p.add_argument('--generation', type=int, default=128)
    p.add_argument('--repeats', type=int, default=5)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    if min(a.threads, a.prompt, a.generation, a.repeats) < 1 or a.gpu_layers < 0 or not a.base_revision.strip():
        p.error('Invalid benchmark settings')
    bench = a.bench.resolve(strict=True)
    models = {k: getattr(a, k).resolve(strict=True) for k in ('q4', 'q5', 'q8')}
    if not bench.is_file() or any(not m.is_file() or m.suffix.lower() != '.gguf' for m in models.values()):
        p.error('Provide an existing executable and three GGUF files')
    hashes = {k: digest(m) for k, m in models.items()}
    if len(set(hashes.values())) != 3:
        p.error('Model artifacts must be distinct')
    result = {'schema': 1, 'base_revision_claim': a.base_revision, 'platform': platform.platform(),
              'bench_sha256': digest(bench), 'settings': {'threads': a.threads, 'gpu_layers': a.gpu_layers,
              'prompt': a.prompt, 'generation': a.generation, 'repeats': a.repeats}, 'models': {}}
    with a.output.open('x', encoding='utf-8') as f:
        for key, model in models.items():
            cmd = [str(bench), '-m', str(model), '-p', str(a.prompt), '-n', str(a.generation),
                   '-t', str(a.threads), '-ngl', str(a.gpu_layers), '-r', str(a.repeats), '-o', 'json']
            run = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=1800)
            rows = validate(json.loads(run.stdout), a.prompt, a.generation)
            if digest(model) != hashes[key] or digest(bench) != result['bench_sha256']:
                raise ValueError('Artifact changed during benchmark')
            result['models'][key] = {'sha256': hashes[key], 'size_bytes': model.stat().st_size, 'records': rows}
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    print('Throughput report written; quality and formal acceptance remain separate.')


if __name__ == '__main__':
    main()

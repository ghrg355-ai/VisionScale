"""Offline EXP-001 preflight; validates an administrator-reviewed local manifest."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
from pathlib import Path

EXPECTED = {'q4': 15, 'q5': 17, 'q8': 7}
HEX = re.compile(r'[0-9a-f]{64}')
REV = re.compile(r'[0-9a-f]{40,64}')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def hardware():
    out = {'os': platform.system(), 'machine': platform.machine(),
           'logical_cpus': os.cpu_count(), 'available_cpus': None, 'ram_bytes': None,
           'cgroup_memory_limit_bytes': None, 'nvidia_gpus': None,
           'runtime_present': {n: bool(shutil.which(n)) for n in ('llama-bench', 'ollama')}}
    if hasattr(os, 'sched_getaffinity'):
        out['available_cpus'] = len(os.sched_getaffinity(0))
    try:
        out['ram_bytes'] = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
    except (AttributeError, OSError, ValueError):
        pass
    try:
        raw = Path('/sys/fs/cgroup/memory.max').read_text().strip()
        if raw.isdigit():
            out['cgroup_memory_limit_bytes'] = int(raw)
    except OSError:
        pass
    cmd = shutil.which('nvidia-smi')
    if cmd:
        try:
            r = subprocess.run([cmd, '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader,nounits'], capture_output=True, text=True, check=True, timeout=5)
            out['nvidia_gpus'] = r.stdout.splitlines()
        except (OSError, subprocess.SubprocessError):
            pass
    return out


def file_type(path):
    # Bounded little-endian GGUF v3 metadata scan; not full tensor validation.
    with path.open('rb') as f:
        limit = min(path.stat().st_size, 64 * 1024 * 1024)
        def read(n):
            if n < 0 or f.tell() + n > limit:
                raise ValueError('Truncated or oversized GGUF metadata')
            data = f.read(n)
            if len(data) != n:
                raise ValueError('Truncated GGUF metadata')
            return data
        def number(fmt):
            return struct.unpack('<' + fmt, read(struct.calcsize('<' + fmt)))[0]
        def skip(n):
            if n < 0 or f.tell() + n > limit:
                raise ValueError('Oversized GGUF metadata')
            f.seek(n, 1)
        def string():
            n = number('Q')
            if n > 4096:
                raise ValueError('Oversized GGUF key')
            return read(n).decode('utf-8')
        sizes = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
        def value(t, depth=0):
            if t in sizes:
                skip(sizes[t])
            elif t == 8:
                skip(number('Q'))
            elif t == 9 and depth == 0:
                kind, count = number('I'), number('Q')
                if count > 2_000_000:
                    raise ValueError('Oversized GGUF array')
                if kind in sizes:
                    skip(count * sizes[kind])
                elif kind == 8:
                    for _ in range(count):
                        value(kind, 1)
                else:
                    raise ValueError('Unsupported GGUF array')
            else:
                raise ValueError('Unsupported GGUF metadata type')
        if read(4) != b'GGUF' or number('I') != 3:
            raise ValueError('Expected little-endian GGUF v3')
        tensors, count = number('Q'), number('Q')
        if not tensors or count > 100_000:
            raise ValueError('Invalid GGUF header')
        found = None
        for _ in range(count):
            key, t = string(), number('I')
            if key == 'general.file_type':
                if found is not None or t != 4:
                    raise ValueError('Invalid or duplicate file type')
                found = number('I')
            else:
                value(t)
        if found is None:
            raise ValueError('Missing file type')
        return found


def validate(manifest, root):
    for key in ('base_revision', 'artifact_revision'):
        if not isinstance(manifest.get(key), str) or not REV.fullmatch(manifest[key]):
            raise ValueError('Require pinned revisions')
    for key in ('base_repository', 'artifact_repository', 'license', 'review_reference'):
        if not isinstance(manifest.get(key), str) or not manifest[key].strip():
            raise ValueError('Missing review metadata: ' + key)
    if set(manifest['models']) != set(EXPECTED):
        raise ValueError('Require exactly q4, q5, q8')
    root = root.resolve(strict=True)
    seen = set()
    for key, expected in EXPECTED.items():
        entry = manifest['models'][key]
        name, expected_hash = entry['file'], entry['sha256']
        if not isinstance(name, str) or Path(name).name != name or not name.endswith('.gguf'):
            raise ValueError('Require a simple GGUF filename')
        path = (root / name).resolve(strict=True)
        if path.parent != root or not path.is_file():
            raise ValueError('Artifact must stay within model directory')
        if not isinstance(expected_hash, str) or not HEX.fullmatch(expected_hash) or expected_hash in seen:
            raise ValueError('Require distinct pinned SHA-256 values')
        if sha(path) != expected_hash or file_type(path) != expected:
            raise ValueError('Artifact hash or declared quantization mismatch: ' + key)
        seen.add(expected_hash)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--model-dir', type=Path)
    args = parser.parse_args()
    if bool(args.manifest) != bool(args.model_dir):
        parser.error('Supply both --manifest and --model-dir, or neither')
    result = {'hardware': hardware(), 'manifest_validated': False}
    if args.manifest:
        result['manifest_validated'] = validate(json.loads(args.manifest.read_text(encoding='utf-8')), args.model_dir)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()

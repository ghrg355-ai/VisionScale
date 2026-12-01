"""Offline P01 prerequisite report; never installs, starts services or grants approval."""
import importlib.metadata as metadata
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DISTRIBUTIONS = ("Flask", "Werkzeug", "pypdf", "Pillow", "defusedxml",
                 "reportlab", "python-docx", "openpyxl", "python-pptx", "uharfbuzz",
                 "gunicorn", "pytest", "playwright")
TOOLS = ("git", "node", "ffmpeg", "pdftoppm", "clamscan", "tesseract", "docker", "ollama")


def installed_version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def worker_probe(root=ROOT):
    worker = root / "private_ai/learning/skill_worker.py"
    if sys.platform != "linux" or not worker.is_file():
        return {"status": "unavailable", "passed": 0, "total": 3}
    cases = [
        ({"operations": ["strip", "casefold"], "value": "  Straße বাংলা  ", "max_output": 32}, {"output": "strasse বাংলা"}),
        ({"operations": ["casefold"], "value": "ß", "max_output": 1}, {"error": "policy_output_limit"}),
        ({"operations": ["unsupported"], "value": "x", "max_output": 1}, None),
    ]
    passed = 0
    for payload, expected in cases:
        try:
            result = subprocess.run([sys.executable, "-I", "-B", "-S", str(worker)],
                                    input=json.dumps(payload).encode("ascii"),
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    cwd="/", env={}, close_fds=True, timeout=3)
            if expected is None:
                ok = result.returncode != 0 and not result.stdout
            else:
                ok = result.returncode == 0 and len(result.stdout) <= 1024 and json.loads(result.stdout) == expected
            passed += int(ok)
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    return {"status": "passed" if passed == len(cases) else "failed", "passed": passed, "total": len(cases)}


def report(root=ROOT):
    packages = {name: installed_version(name) for name in DISTRIBUTIONS}
    executables = {name: shutil.which(name) is not None for name in TOOLS}
    with sqlite3.connect(":memory:") as con:
        con.execute("PRAGMA foreign_keys=ON")
        foreign_keys = con.execute("PRAGMA foreign_keys").fetchone() == (1,)
    supported_python = sys.version_info[:2] in ((3, 12), (3, 13))
    worker = worker_probe(root)
    core_packages = [name for name in DISTRIBUTIONS if name != "playwright"]
    core_present = all(packages[name] is not None for name in core_packages)
    return {"schema_version": 1, "python": ".".join(map(str, sys.version_info[:3])),
            "python_ci_version": supported_python, "platform": sys.platform,
            "sqlite_foreign_keys": foreign_keys, "packages": packages, "executables": executables,
            "worker_probe": worker,
            "core_prerequisites_present": bool(supported_python and foreign_keys and core_present and worker["status"] == "passed"),
            "full_acceptance_verified": False,
            "limitations": ["Package presence is not import, version compatibility or dependency validation.",
                            "Executable presence is not proof of working services, browser binaries or models.",
                            "No application, network, Docker or live model acceptance tests were run."]}


def main():
    result = report()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["core_prerequisites_present"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

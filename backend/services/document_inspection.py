"""Bounded inspection of quarantined attachments."""
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}
TEXT_LIMIT = 20_000
slots = threading.BoundedSemaphore(2)


def _ocr(data, directory, environment, languages):
    # Bound the native OCR process and capture stdout in a size-limited file.
    command = [
        "/usr/bin/setpriv", "--no-new-privs",
        "/usr/bin/prlimit", "--as=805306368", "--cpu=8", "--fsize=131072",
        "--nofile=64", "--core=0", "--",
        "/usr/bin/tesseract", "stdin", "stdout", "-l", languages, "--psm", "3",
    ]
    with tempfile.TemporaryFile(dir=directory) as output:
        subprocess.run(
            command, input=data, stdout=output, stderr=subprocess.DEVNULL,
            timeout=10, cwd=directory, env={**environment, "OMP_THREAD_LIMIT": "1"},
            check=True,
        )
        output.seek(0)
        return output.read().decode("utf-8").strip()[:TEXT_LIMIT]


def inspect(name, data):
    if len(data) > 5 * 1024**2 or not slots.acquire(blocking=False):
        raise ValueError("Unavailable")
    suffix = Path(name).suffix.lower()
    environment = {"PATH": os.defpath, "LANG": "C.UTF-8"}
    try:
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, "-I", str(Path(__file__).with_name("document_parser.py").resolve()), suffix],
                input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=10, cwd=directory, env=environment, check=True,
            )
            if len(result.stdout) > 150000:
                raise ValueError("Inspection output too large")
            inspection = json.loads(result.stdout)
            if suffix in IMAGE_SUFFIXES and os.environ.get("VISION_IMAGE_OCR") == "1":
                languages = os.environ.get("VISION_IMAGE_OCR_LANGUAGES", "eng")
                if languages not in {"eng", "ben", "eng+ben"}:
                    raise ValueError("Unsupported OCR languages")
                inspection["text"] = _ocr(data, directory, environment, languages)
                inspection["metadata"]["ocr_languages"] = languages.split("+")
                inspection["metadata"]["text_extraction"] = "tesseract"
            return inspection
    except (subprocess.SubprocessError, OSError, ValueError) as exc:
        raise ValueError("Inspection rejected") from exc
    finally:
        slots.release()


def visual_image(name, data):
    suffix = Path(name).suffix.lower()
    if suffix not in IMAGE_SUFFIXES or len(data) > 5 * 1024**2 or not slots.acquire(blocking=False):
        raise ValueError("Visual analysis unavailable")
    try:
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, "-I", str(Path(__file__).with_name("document_parser.py").resolve()), suffix, "--visual"],
                input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10, cwd=directory,
                env={"PATH": os.defpath, "LANG": "C.UTF-8"}, check=True,
            )
        if len(result.stdout) > 2 * 1024**2 or not result.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Invalid visual preview")
        return result.stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("Visual analysis unavailable") from exc
    finally:
        slots.release()

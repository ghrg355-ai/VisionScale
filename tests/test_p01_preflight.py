"""Preflight cannot be confused with application acceptance."""
from pathlib import Path
import sys

import pytest

from scripts import p01_preflight as preflight


def test_missing_dependency_never_reports_ready(monkeypatch):
    monkeypatch.setattr(preflight, "installed_version", lambda name: None if name == "Flask" else "present")
    monkeypatch.setattr(preflight, "worker_probe", lambda root: {"status": "passed", "passed": 3, "total": 3})
    result = preflight.report()
    assert result["packages"]["Flask"] is None
    assert result["core_prerequisites_present"] is False
    assert result["full_acceptance_verified"] is False


def test_ready_is_not_acceptance(monkeypatch):
    monkeypatch.setattr(preflight, "installed_version", lambda name: "present")
    monkeypatch.setattr(preflight, "worker_probe", lambda root: {"status": "passed", "passed": 3, "total": 3})
    result = preflight.report()
    assert result["core_prerequisites_present"] == (sys.version_info[:2] in ((3, 12), (3, 13)))
    assert result["full_acceptance_verified"] is False


def test_missing_worker(tmp_path):
    assert preflight.worker_probe(tmp_path) == {"status": "unavailable", "passed": 0, "total": 3}


@pytest.mark.skipif(sys.platform != "linux", reason="Linux resource-limited worker")
def test_real_worker_probe():
    root = Path(__file__).resolve().parents[1]
    assert preflight.worker_probe(root) == {"status": "passed", "passed": 3, "total": 3}

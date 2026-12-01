# P01 local preflight and runner recovery
Baseline 40409565fbb833d09199a45715648e3d8f0371ed. Run from a private checkout with Python 3.12 or 3.13:
```sh
python scripts/p01_preflight.py
```
The standard-library-only command reports installed distribution versions, executable presence, SQLite foreign keys and three direct probes of the existing Linux restricted text worker. It does not install dependencies, contact network services, read credentials or start the application. Exit 1 means the limited core prerequisite probe is not ready. Exit 0 does not establish full acceptance, version compatibility, successful imports, tool availability, service readiness or permission to execute skills. Inspect every field. Keep any shared diagnostic output free of credentials/private data.

Fresh local execution in /tmp/p01fresh, Python 3.13.5:
- Reconstructed skill_worker.py and skill_test_runner.py and verified git hash-object matches 23bfcd8caa39ad1fc1b165a6893ea16ad3cca98e and c12bf18193ddbf83a9a7b3748dc8a83d78dd9707.
- Direct subprocess test harness: 84 operation combinations, 3 Unicode output-limit cases and 3 invalid request cases; 90 assertions passed.
- New preflight script and test module: 4 passed in 0.18s (PYTHONPATH=. python -m pytest -q tests/test_p01_preflight.py in reconstructed workspace); actual preflight 3/3 worker probes passed, SQLite foreign keys true, exit 1.
- Missing distributions: Flask, Werkzeug, gunicorn, uharfbuzz. Installed Pillow 12.3.0 and pypdf 5.9.0 do not meet repository requirements Pillow==13.0.0 and pypdf>=6,<7. Docker, Ollama and clamscan missing. Playwright and Chromium available, but no application server started.
- pip install --dry-run for Flask and uharfbuzz failed with DNS resolution errors; this is not proof that packages do not exist.
- Latest baseline CI 46502962529 (7 jobs), 46502962532 (2 jobs), 46502962504 (1 job): all failed, empty runner names, zero recorded steps.
- Prior isolated suite totals were not fully reproduced in this session; do not add overlapping counts. Full repository checkout unavailable in local runtime; only worker/runner files and newly authored preflight/test reconstructed. No database lifecycle, HTTP, full background worker, browser, Docker or live model acceptance claimed.

## Recovery on an authorized Linux host
1. Inspect the actual GitHub Actions failure annotation in the private diagnostic run. Check Actions settings and account usage/billing if indicated by the annotation; do not change budgets or privacy automatically.
2. In a clean private checkout, create a virtual environment and install the declared dependencies using an authorized package source. Follow docs/DEPLOYMENT.md and .github/workflows/verification.yml for system requirements. Run pip check and preflight, then the complete existing verification workflow, including historical migration checkout, browser matrix, staging and live model checks. Use isolated test databases, never production data.
3. Preserve failed assertions and logs privately; fix reproducible defects and rerun. P01.5 remains blocked, P01.6 and P01.8 partial, formal acceptance pending.

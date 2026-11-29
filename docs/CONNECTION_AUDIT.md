# Step 31B connection audit

Baseline d9c9244: GitHub Actions run 46111136264 recorded 14 passing tests on Python 3.10 and 3.12, successful compile and both JS checks. Python 3.10 pip-audit reported 20 findings in filelock and setuptools; Python 3.12 audit passed. CI now uses a clean virtual environment, upgrades packaging tools and checks deployment dependencies as well. No vulnerability exclusions. New integration tests cover package imports, served frontend assets, route methods and foreign keys. New run results pending. Live Ollama, Docker and browser tests remain pending. No public deployment.

Run 46111511358: both versions passed 18 tests and 49 subtests; Python 3.12 passed audit, Python 3.10 reported 17 filelock findings. Python 3.10 reached upstream EOL 2026-10-01 (https://peps.python.org/pep-0619/). Supported CI targets now 3.12 and 3.13; require filelock >=4.2.1 in test tooling. No audit exclusions. Docker remains 3.12. New run required before Step 32.

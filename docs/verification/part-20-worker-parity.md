# Part 20 — Restricted worker parity and policy boundaries

Baseline 176d0bc7424e762c0997b1e0be8c133854a63b1b. Latest verification run 46384583271, runner diagnostic 46384583390 and compatibility 46384583270 completed failure. Current runner failure cause remains unverified.

Added 94 regression cases: all 84 ordered operation sequences of length one to three, two eight-operation sequences, three rejected Unicode output-expansion boundaries, three accepted exact output boundaries and two repeated-operation policy denial cases. Real restricted worker execution is compared with the deterministic policy interpreter; no execution authority is expanded.

Actual local run: /tmp/vs20combined, Python 3.13.5, python -m pytest -q: 155 passed in 6.24s (61 previous cases plus 94 new cases). Original twelve source/test hashes matched the prior combined regression snapshot; new test blob 25322375870529d5ed45447ab97b173ac84dee0e. The existing isolated reconstruction uses empty package initializers rather than full application imports. This verifies selected standard-library-only modules, not authenticated HTTP, database lifecycle, deployed services or live AI.

Checked Python environments: Flask and Werkzeug absent; Docker and Ollama executables absent. Part 20 remains 8/10 checked source milestones; 20.5 and 20.10 open. Existing production source, security policies, workflow gates and user data unchanged. No final acceptance claim.

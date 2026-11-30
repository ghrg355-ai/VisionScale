# Part 20 — Bounded test report verification

Baseline e28526a9d94597b6f042a39d0e857f924c0fc7fa. Latest verification run 46383842979, compatibility run 46383842755 and runner diagnostic 46383842750 completed failure. Specific runner cause remains unknown.

Replace serialization of untrusted deterministic report values with exact-type comparison that traverses only the expected, trusted report structure. Preserve outcome reproduction and all existing approval requirements. This does not change separate database binding checks.

Actual local run: Python 3.13.5, pytest 9.0.2, /tmp/vs20report, python -m pytest -q. Baseline with nine added regression cases: 20 passed, 2 failed (pure Python encoder RecursionError on deep input, and cyclic in-memory input produced a different ValueError). Fixed: 22 passed in 0.05s. The C encoder already rejected the tested deeply nested value; no claim that it reproduced the same exception. Cyclic values are in-memory robustness cases, not valid JSON.

Exact original blobs verified: report verifier 2d29103cf9234b837da983666d61a495588b022e, runner c12bf18193ddbf83a9a7b3748dc8a83d78dd9707, tests fbab07be52b9c5a92b8ab8d932e646ed0ef04e92. Fixed verifier f99d5c2aa138ef4caa61be916aef98694edc0e0b, updated tests 3035ef0a05f05e0908aed37040bdd9a81bbe00eb. Isolated source copies with empty package initializers, no full app or database test. Flask, Werkzeug, Docker and Ollama unavailable in local environment. Part 20 stays at 8/10 checked source milestones, 20.5 and 20.10 open. No production change, no broadened execution authority, no final acceptance claim.

# Part 20 — Skill development acceptance status

Main branch. Source remains private. This is restricted declarative text processing, not a general code sandbox.

| Step | Status |
|---|---|
| 20.1 | Selected source audit and snapshot fixes committed |
| 20.2 | Initial versioned capability contract implemented |
| 20.3 | Admin-only descriptive capability endpoint; isolated contract check passed; broader permission management pending |
| 20.4 | Existing bounded interpreter and early input rejection; general isolation pending |
| 20.5 | Deterministic test persistence and preflight snapshots; isolated correction test persistence passed |
| 20.6 | Explicit model correction integrated into test store and application controller; isolated mocked-model tests passed |
| 20.7 | Existing Admin review, exact test binding and disabled installation retained; full integration pending |
| 20.8 | Existing version management and rollback retained; full integration pending |
| 20.9 | Existing allowlist and resource bounds retained; general runtime isolation pending |
| 20.10 | Final acceptance open |

## New source

443624d8c3713000bfd60b8d84bdf4313d416c41 adds POST /api/research/skill-proposals/<pid>/corrections through the existing model callback. Explicit confirmation, current active Admin, current proposal, failed exact test/report binding, unpaused AI control, original cases unchanged and restricted operation validation required. Model call outside the write transaction; rechecks authorization, pause, version and evidence before persisting a separate test. No automatic approval or installation. Original failed test retained. No durable correction-parent link or automatic retry loop added. 7a4b0196553d7a31047aff4bf8f937328d5d93af adds revocation and supersession regression cases.

## Actual local testing

In /tmp/vs20all, python -m pytest -q: **9 passed in 0.06s**. Separate isolated suite, not the full repository. Exact Git blobs matched skill_test_store.py (802100b6661b81bd43223d857390ccc086e62b14), skill_test_runner.py (c12bf18193ddbf83a9a7b3748dc8a83d78dd9707), skill_correction.py (b601b979a8f239ede997a02d54b8e3c19676129f), skill_capabilities.py (c3c615678e106435186fe0db5c81e34e31b786bc), skill_report_verification.py (2d29103cf9234b837da983666d61a495588b022e). SQLite fixture used minimal synthetic authorization/proposal tables, stubbed research evidence and simulated model callback. Nine cases: successful new test, unchanged cases, disallowed operation, unauthorized requester, stale digest, pause during callback, supersession during callback, revocation during callback and capability denial. No live model calls. Full repository regression suite not executed.

## Outstanding gates

Flask dependency unavailable locally. Real application/HTTP, UI, live model, approval/installation/rollback and recovery integration remain unverified. CI at 443624d: verification run 46354130935, diagnostic 46354130917 and compatibility 46354130855 all completed failure. Prior billing issue remains unresolved; fresh cause not independently established. Broader generated-code execution, capability-specific permission policies and production security are not certified. Part 20 remains partial and earlier acceptance gates stay open.

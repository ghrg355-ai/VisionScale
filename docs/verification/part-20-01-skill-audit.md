# Part 20.1 — Existing AI skill system audit

Baseline 1986de66a24d2d1632ba13cb98f9547e1178ab0a. Main branch.

## Existing source audit

Inspected the declarative runner, proposal generation, persistent test store, reproducible report verification, review and approval, installation and activation, version history and execution controller. The existing runner is bounded_text_v1: four allowlisted text operations, maximum eight operations, twenty supplied test cases, 4096-character input and 16384-character output. It is not a general-purpose sandbox or arbitrary generated-code runtime. Test success does not verify general proposal requirements. Installation starts disabled; execution requires active Admin, unpaused AI control, enabled installation and current exact approval.

## Implemented correction

Commit 5574032707335e8b28680862a8fe4518b63bc93d pins skill review history, current approval, installation inventory, version listing and version comparison to the existing read_snapshot helper. Reads preserve caller-owned transactions and standalone snapshots release on exit. Concurrent revocation can still occur after a read; the returned state is point-in-time, not a permanent authorization. Existing write transaction and execution checks are unchanged.

Two repository lifecycle tests added for concurrent inventory/revocation and caller-owned transaction preservation. These repository tests have not been executed in this environment.

## Actual local evidence

In /tmp/vs20, Python pytest 9.0.2, `python -m pytest -q tests/test_versions_fixture.py`: **3 passed in 0.06s**. Tested consistent version listing, version comparison during a concurrent SQLite WAL write, and preservation of caller transaction on permission error. Exact Git blob hashes matched skill_versions.py (0e8062783756a66bba4e84ee553c944dc69eebcb) and read_snapshot.py (d751af1147091ca4741cf4bda09272de4f0ef5da). Authorization, proposal and approval dependencies were synthetic SQLite fixtures; the tests did not execute the updated approval or inventory modules. No full checkout or Flask dependency available locally. Prior CI acceptance blockers remain open.

## Next

20.2 advanced skill development architecture: define bounded capability contracts and compatibility rules without granting arbitrary execution. Preserve existing artifact and approval semantics. Do not claim installation of general generated software, model training or production readiness.

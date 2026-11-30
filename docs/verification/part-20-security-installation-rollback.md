# Part 20 — Permission, installation, rollback and execution security

Source commit 3daee1288d20fbbd5de3396f8644f42232d68819, additional tests 40d230c7369dcda29f8ec99985539cc593507ae2. Main branch.

## Implemented

- Enforce bounded_text_v1 approval scope at installation, activation and execution. Deny unrecognized scopes; continue validating the exact artifact and current approval.
- Recheck active Main Admin and unpaused AI control inside installation write transaction. Deny activation and execution when paused or missing control. Emergency disabling stays available to the active Main Admin. Return HTTP 503 for paused installation or activation.
- Idempotent installation now checks existing proposal ID, skill name and artifact digest before returning an existing installation. Require positive integer review ID.
- Verify skill history in one read snapshot, including exact proposal digest in historical review/test binding.
- Rollback regression confirms new proposal requires new tests, exact new review, new disabled installation and explicit activation; prior installation cannot run.

## Measured tests

Local /tmp/vs20final, python -m pytest -q tests/test_installation_fixture.py: **8 passed in 0.07s**. Copied the eight repository regression test bodies and seeded fixture into a separate local test module. Verified exact Git blob hashes for skill_capabilities.py (ceeb3db55bc79a03df8f0ce6d706e708c4fdf808), skill_installation.py (bd5b6a9459fcf4f5e882e4cc6fc0e3d8e682f886), skill_review.py (22a38d4d659eff647339245b5a6f8714a5ff086f), skill_recovery.py (2cd379a28256be5d8c82c0b2649e9291ad8dc65f), skill_test_store.py (ade63884a36e89c4ad8f11ed2b30d12ceb30a111), runner (c12bf18193ddbf83a9a7b3748dc8a83d78dd9707) and migrations 006, 010–013 (d916799baac377ea69ab0202110872be6fa15240, 39eb57c9e4e2fb374e4aaa7e07e4f897b8226457, 094d85f747c81ea03b8436b97222f70e1874308f, ec624ced51f28effcd80019b94165d0fa4531f2f, 38e980a72e146791ea1c687a89786fea6cbdc506).

Tests exercised pause/install/emergency disable, corrupt existing binding, unknown approval scope, full fresh rollback lifecycle, revoked Admin, missing pause control, revoked review, and corrupted installation recovery verification. Used actual SQL migration files, minimal auth/control fixture, exact extracted active_admin and get_proposal helpers in partial upstream modules, and mocked research evidence. Full repo tests and Flask HTTP routes not run. Separate previous correction fixture rerun in /tmp/vs20lineage: **13 passed in 0.08s**; not a combined full application test.

## Acceptance limits

CI at 3daee12: verification 46355115793, runner diagnostic 46355115856, compatibility 46355115783 all completed failure. Prior billing restriction unresolved; latest failure cause not independently established. Flask unavailable locally (importlib check). General generated-code sandbox, configurable capability-specific permission policies, live model, full HTTP/UI, complete backup/restore and production acceptance remain unverified or undeveloped. Existing restricted runner is intentionally not an OS sandbox. No schema migration or permission expansion. Restricted source milestones 20.7 and 20.8 have isolated lifecycle evidence, not final acceptance. Keep 20.10 unchecked.

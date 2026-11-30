# Part 20 — Migration and recovery verification

Source fix cfba4b87ebebac02253169f93834f4363ef3234b; migration/backup tests 4d58bbe184b48af3682afa54ba9c26831f092085; populated skill restore test 33c2f00cd836bbf83eea67d5665d29e90819f86c. Main branch.

## Verified and corrected

Recovery now rejects a missing required skill table when its migration (010–013, 015–016) is recorded as applied. The check runs before copying a database. Existing older databases without the migration ledger remain compatible. This is a targeted table-presence check, not a comprehensive schema authentication mechanism.

Local workspace /tmp/vs20accept:
- All sixteen SQL migrations 001–016 matched their repository Git blob hashes. Migration manager 7a927da2e48f9b5d6070106d64263fad99defc88 and original migration tests also matched.
- Original full legacy migration and research migration tests: 3 passed in 0.12s.
- After the recovery fix and seven additional schema backup tests: python -m pytest -q tests/test_full_migration_upgrade.py tests/test_research_migration_integration.py — 10 passed in 0.32s. Exact updated recovery.py blob 0e0d590c6c8a2fa3127808287e614006a0971364 and test_full_migration_upgrade.py blob dcb6ea4315860cc5679598cdc38a1118608cc48e matched. Tests cover each missing migrated skill table, intact backup, fresh and incremental migrations, idempotence, legacy conversation preservation and SQLite integrity.
- Separate populated skill restore case: python -m pytest -q tests/test_installation_fixture.py::test_offline_restore_preserves_policy_but_revokes_execution — 1 passed in 0.09s. Copied the new repository test body into the existing isolated local fixture. Actual SQLite backup/restore, actual skill and permission services, minimal auth/control tables and mocked research evidence. Policy history preserved, previous approval revoked, installed skill disabled, AI paused and auth sessions cleared. Unpausing does not restore old approval. Backup itself remains unchanged.

## Remaining acceptance gates

The full application schema bootstrap and deployed database are not tested by these legacy fixtures. Full HTTP/browser/live-model acceptance and production backup/restore verification remain open. CI at 33c2f00: runner diagnostic 46362400123, compatibility 46362400216 and verification 46362400151 completed failure; latest individual failure cause not independently established. Prior billing restriction remains unresolved. Local Flask dependency is unavailable. No live user database was touched. Part 20.5 and 20.10 remain open; the isolated migration and recovery checks are complete within measured scope.

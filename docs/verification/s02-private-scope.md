# S02 — Private-only access: implementation evidence

Baseline: main at d9e133c6. Scope: no new registered users; no public website operation in this phase.

## Source changes
- d9e133c6: registration route removed, non-admin login/session denied, public preview session registration removed from app. Reusable media modules retained for deferred public phase.
- e5cebc85: shared SQLite singleton-admin eligibility checks used by login and cookie identity; requires id=1, matching active admin and non-expired session.
- 3a23883a: updated system, conversation and messaging HTTP regressions to reject legacy users and existing legacy cookies. Existing owner-scoping primitives and legacy database rows preserved.
- Inspected messaging worker/claim: existing active singleton admin predicates prevent legacy user queue admission. Service token endpoints remain separate and authorized; not exposed as browser chat credentials.

## Local verification
Command: PYTHONPATH=. python -m pytest -q tests/test_private_scope_policy.py in isolated directory with exact source and test files.
Result: 12 passed in 0.06s. Tested blob hashes: security/private_scope.py 1add3b2ff7949fdf8cb0af71f62fead078ae5895; tests/test_private_scope_policy.py 8643bea8c160472726a1fca93b786e45785f81b0. Covers valid/expired/unknown/legacy/unbound/disabled sessions and account eligibility, preservation of legacy data. Not a full application test.

## Open gates
- Execute new/updated HTTP regressions and full repository suite; local Flask/Werkzeug absent.
- Verify application route map with former public environment flags enabled, and authenticated private preview delivery.
- Audit remaining deployment docs/configuration, legacy background workloads, access routes and safe data migration before final acceptance.
- Verify actual browser and private staging. Prior CI runner failures unresolved.
- Do not delete historical accounts, migration history, or reusable public media code without a safe reviewed migration. S02 remains open.

## Follow-up: private route contract
- 54e8566b: exact endpoint/path/method exception contract for login, static/PWA assets, health, independently authenticated AI service endpoints and admin-owned preview retrieval; other registered routes must carry the admin decorator marker. Retired registration and public-session endpoints denied even when marked. Security boundary enforces this policy before route execution. Removed obsolete registration environment switches from both Compose files.
- Added fresh-process application route map and HTTP preview regression with obsolete public flags enabled; **not executed locally** (Flask and Werkzeug unavailable). Unknown future routes are rejected, not automatically exposed. Existing preview owner keys retained for data compatibility.
- Reran original and new policy suites together in /tmp/vision-s02 using PYTHONPATH=. python -m pytest -q tests/test_private_scope_policy.py tests/test_route_policy.py: 28 passed in 0.06s. New exact tested blob hashes: route_policy.py 75750efd9ce80c463248b38c52ceaa815e174d61; test_route_policy.py 040fd888042e57a3a3aea58d7390f699b76e6f4a. This is an isolated suite, not proof of HTTP integration.
- Latest completed verification run checked at baseline b237f93f: 46459299614 failed; runner diagnostic 46459299494 also failed. No claim of new CI acceptance.
- Updated local deployment guidance; public website and user-account operation remain outside active scope. Full runtime tests, background workload review, legacy-data migration review and final security acceptance are outstanding.

## Reverification at 2e089a35
- Exact original four policy blobs independently reconstructed, Git hashes matched, 28/28 tests passed in 0.11s; 47/47 combined with new S03 tests. CI run 46459970153: seven jobs failed with zero executed steps. Full runtime acceptance remains open.

## S02 work-package recheck at ceeea1a9

- W01: existing singleton account/identity reviewed; new atomic local bootstrap helper and CLI integration create account, identity and audit event in one immediate transaction; reject existing or disabled legacy admins, preserve old users. Seven isolated tests cover duplicate/concurrent bootstrap, rollback, clean transaction and existing records. Actual CLI integration not executed.
- W02: inspected password validation, hashed sessions, expiration, singleton session guard, cookie controls, CSRF/request header, rate limiting, AI permission and service-token endpoints. Existing session-eligibility tests pass; full authentication, service credential expiry/rotation, in-flight revocation and HTTP integration remain open.
- W03: existing default-deny route contract, retired registration/public session denial, independently authenticated preview exception and fresh-process test inspected. Policy tests pass; actual Flask route map, preview ownership and legacy worker workload tests remain open.
- W04: inspected app database initialization, 16-migration checksum/transaction manager, hierarchy schema and local Compose declarations; no migration changes or destructive operations. Full fresh/legacy database migration, backup/restore and production config verification remain open.
- W05: isolated tests executed in /tmp/vision-s02-current with reconstructed exact files: PYTHONPATH=. python -m pytest -q tests, 35 passed in 0.18s. Hashes: security/admin_bootstrap.py e94b052f4cd5df52eee38ada3ab2548b9381742f; tests/test_admin_bootstrap.py 954d7cbf20fb3f76871175e001be5ae616795971; security/private_scope.py 1add3b2ff7949fdf8cb0af71f62fead078ae5895; tests/test_private_scope_policy.py 8643bea8c160472726a1fca93b786e45785f81b0; security/route_policy.py 75750efd9ce80c463248b38c52ceaa815e174d61; tests/test_route_policy.py 040fd888042e57a3a3aea58d7390f699b76e6f4a. These are isolated SQLite/policy tests, not whole-application tests.

Environment lacks Flask, Werkzeug, uharfbuzz, Docker and Ollama. Latest inspected main verification 46473462844, compatibility 46473462700 and runner diagnostic 46473462678 failed. Earlier verification 46472946572 had seven failed jobs with zero steps executed. Root cause unverified; no new CI acceptance claimed. S02 remains partial; all five packages have been reviewed, but runtime gates are not complete. Next: restore verification runner and execute actual private route/auth/DB integration, worker and staging tests. Preserve S03/S04 prerequisites before S05.

## S02 follow-up — approval lifecycle and service credentials

Baseline: 343995980382a73d45ae6cf967774a52b3ee69f9. Latest verification run 46474334204: all seven jobs failed, zero executed steps; compatibility 46474334138 and runner diagnostic 46474333987 also failed. No confirmed runner root cause. Local Flask, Werkzeug, uharfbuzz, Docker and Ollama remain unavailable. Playwright package exists but full application/browser tests cannot execute without the app dependencies.

- Fixed unused approved diagnostic/research/etc. approvals becoming executable again after identity or capability disable/re-enable. Revocation updates unexecuted approved records to rejected (existing schema), preserves executed history, occurs in the configuration transaction, and records a count audit event. Offline restore also rejects unused approved records and preserves completed history. Pending requests still require human review. The broader immutable scoped approval design remains S06/S07.
- Extracted service credential verifier into a pure module; invalid header/expired or corrupt stored credentials fail closed, a rotated/revoked stored credential never falls back to the environment. Existing operator-provisioned environment token without expiry remains compatible; configure an expiry and rotate promptly.
- Added HTTP disable/re-enable and offline restore integration regressions. These integration tests were added but not executed in this turn.
- Executed isolated exact-file suite at /tmp/vision-s02-current: PYTHONPATH=. python -m pytest -q tests — 54 passed in 0.22s (35 prior, 6 approval revocation, 13 service credential). New tested blob hashes: approval_revocation.py ef5e1ce34b7a6f20f66ef46af46bd534c8fe0446; test_approval_revocation.py 2ec7616a4ffde09768150ab7472c0c57771c1b70; service_credentials.py 2a4133455ece196490c47d47e3c655ad5490b7ef; test_service_credentials.py 8172e852432a07ea0414c7f73386b31afcf22bfa.
- Reviewed existing worker claim/dispatch and post-model singleton and pause checks, migration/restore code and staging network configuration. No whole-application worker execution, complete migration replay, actual authenticated HTTP, browser or Docker verification performed. S02 remains partial; next restore runnable verification environment, execute all integration tests and resolve failures. No new dependency installed, no production deployment, no secrets or private data committed.

## S02 follow-up — worker authority and migration integrity

Baseline: 290909623800464efb65614b13c4615ce58115ff. Verification 46476846116 failed with seven jobs and zero executed steps; runner diagnostic 46476846098 and compatibility 46476845410 failed as well. Flask, Werkzeug, uharfbuzz, Docker and Ollama are still unavailable. A pip dry run for Flask/uharfbuzz could not resolve Flask from the available package source; no installation performed. Runner root cause remains unverified.

- Added shared queue authority predicate: active singleton Admin, explicitly owned conversation with existing metadata, not archived or soft-deleted, unpaused AI. Missing or unbound ownership fails closed; existing reviewed legacy binding process is preserved. Worker selection and atomic claim share the same predicate; processing entry, streaming checkpoint and final publication recheck current authority. Existing named-personality capability check retained. Invalid jobs remain unclaimed rather than consuming attempts; no destructive cleanup or new migration.
- Added 21 isolated SQLite worker authorization cases covering wrong account, disabled or non-singleton Admin, missing control, pause, owner mismatch/unbound/missing metadata, archive, soft deletion, cancellation, retry limit, post-claim withdrawal, concurrent atomic claim. Added five isolated migration-manager cases with synthetic SQL covering idempotency/checksum, rollback, version gap, newer ledger, foreign key violation.
- Executed PYTHONPATH=. python -m pytest -q tests in /tmp/vision-s02-current: 80 passed in 0.96s (54 prior + 21 queue + 5 migration). Exact tested blob hashes: backend/repositories/queue_authority.py 21d3a32f691322bc555bdb2150858638e13d325d; tests/test_queue_authority.py 71d7d81c51ad8455a08f105cf6c403dd1a868f64; tests/test_migration_security.py f2c39b157538ebb9fad4fddfb3f9a712940bbbed; database/migration_manager.py 7a927da2e48f9b5d6070106d64263fad99defc88 (unchanged).
- Application integration changes in app.py, messaging_service.py, streaming_service.py and messaging_worker.py are source changes, not executed against Flask/real workers. No full 16-migration replay, authenticated HTTP, actual browser, private Docker or live model tests in this turn. S02 remains open pending real integration acceptance. Do not mark completed from isolated tests alone.

## S02 follow-up — actual SQL migration replay matrix

Baseline: c6cde25c45e60673ce0213648506cdc08be5681d. Reconstructed all 16 actual SQL migration files from this commit in the isolated local workspace. All 16 Git blob hashes matched the remote tree, as did the unchanged migration manager (7a927da2e48f9b5d6070106d64263fad99defc88). Added tests/test_s02_migration_matrix.py (tested blob ddf4a8bd4927bcb94dc354e39912f4eca1e46b1b).

- Executed migration replay from each historical ledger boundary 0 through 16 on independent populated legacy SQLite fixtures, followed by repeated current migrations. All 17 scenarios passed. Verified existing message text, owner and organization where applicable, preservation of prior migration ledger entries, 16 final entries, foreign keys and database integrity. No historical migration modified.
- Command: `cd /tmp/vision-s02-current && PYTHONPATH=. python -m pytest -q tests`. Result: 97 passed in 1.21s (80 prior isolated tests + 17 real SQL replay cases). This is not the whole repository suite or the app.db startup/restore integration test.
- Latest inspected CI verification 46477564301: seven failed jobs, zero executed steps. Compatibility 46477564330 and runner diagnostic 46477564352 failed. Root cause remains unverified. Local Flask, Werkzeug, uharfbuzz, Docker and Ollama unavailable; Playwright present but not a substitute for running app.
- S02-W04 real SQL replay gate passed in isolated scope; application initialization/concurrency, backup restore integration, actual authenticated HTTP, worker execution, browser, private staging and CI remain open. S02 remains partial. This commit adds regression tests and evidence only; no production source or configuration changes.

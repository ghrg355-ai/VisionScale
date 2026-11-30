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

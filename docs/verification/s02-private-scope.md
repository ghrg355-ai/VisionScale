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

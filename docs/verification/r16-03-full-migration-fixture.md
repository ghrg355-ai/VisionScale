# R16.3 extended migration verification

Source commit 2a47572ee7e3eb2ba26e20f4f29722d7b181d419. Python 3.13.5, pytest 9.0.2. Actual local execution: python -m pytest -q tests/test_full_migration_upgrade.py tests/test_research_migration_integration.py — 3 passed in 0.14s.

All 13 SQL migration files, migration_manager.py and both executed test files matched GitHub blob hashes. The two new cases use a populated minimal legacy conversation/auth schema fixture, direct migration 001–013 and an incremental upgrade from 005 to 013. Existing conversation, messages, ownership and folder are preserved; triggers, repeat migration, checksums, FK checks and SQLite integrity checks pass within this fixture.

Original tests/integration/test_migrations.py contained obsolete counts of five; corrected to thirteen in commit 3a317da36651250f79eb212ef300b3279079b32a. That entire test module, actual app.db() startup, concurrent app initialization, full production database upgrade and full CI were not executed here. No production acceptance or main merge. The stale expectations are a verified source defect, not a confirmed explanation for all previous CI failures.

R16.1: app.py blob 0046ce7af273dd4862a36e47003c364248392656 registers all nine research/skill controllers and calls migrate. Static registration only; runtime acceptance open.

R16.2: commit 6cb45eb4885171a76b6071b8ce352d016a33a1c0, run 46305683487, all five jobs failed. Python 3.13 job 141480355068 log retrieval returned 404 BlobNotFound. Root cause unknown.

R16.3: actual local execution `python -m pytest -q tests/test_research_migration_integration.py`: 1 passed in 0.06s. Migration manager, SQL 006–013 and integration test (10 files) matched recorded Git blob hashes. Synthetic baseline 001–005, incremental and fresh schema equivalence, repeat execution and FK checks. Full application baseline and populated legacy upgrade remain unverified. No main merge or production acceptance.

# P01 programming foundation — partial acceptance
Source commit: 561ec9a878bc9360b278b2c27f5f4e5a00ce9aa4. Baseline 893fff6db7b953f8e409aa934e086cf1e582bf33.
- P01.1–P01.4: private main access and skill source inventory reviewed. Existing proposal, approval, installation, policy, version and recovery services are restricted to bounded_text_v1 (four text operations). No unrestricted execution or plugin installation is implied.
- P01.5: baseline CI run 46488816674 all seven jobs failed with zero recorded steps; diagnostic and compatibility also failed. Cause not established. Local Python 3.13.5, pytest 9.0.2; Flask, Werkzeug, uharfbuzz, Docker and Ollama unavailable in observed environment.
- P01.6: installation schema and lifecycle source reviewed, full migration/database/worker tests not run.
- P01.7: 400 planned entries / 40 departments in skill_catalog.py, stable IDs D01-S01 through D40-S10, descriptive only, no authority. EDU01–EDU10 and full 83-entry teaching detail remain separate requirements.
- P01.8: existing capability_contract includes target_catalog; existing admin route and runner unchanged. Local isolated test command: PYTHONPATH=. python -m pytest -q tests (in /tmp/vision-p01 with the five exact blob-matched files below). 7 passed in 0.04s. This is not full-repository or HTTP testing.
- P01.9: private main source commit succeeded; full CI and runtime acceptance pending.

Local Git blob hash checks matched committed catalog ea31ea391355bd97dcf1d2c99598177b40c615c0, catalog tests cdc0a3e107efc5841d49e5283791bc31a0a29b7f, capability module c0360482fd697db02828aaf36c0e94f00feecb28, capability tests 042791f4d287d65f34f54430c8bf03b9d8b6b2d9, unchanged runner c12bf18193ddbf83a9a7b3748dc8a83d78dd9707. No external packages installed. No schema changes. Catalog entries are not proof of working skills or grants to either personality.

Next: restore CI execution, exercise actual database lifecycle, authenticated endpoint, browser and worker tests; fix failures; preserve S02 acceptance gate. P01 stays partial.


P01 follow-up: 134 isolated tests passed, including actual restricted worker and all 17 historical migration boundaries plus 3 new populated skill-policy upgrade tests. Full application lifecycle and CI acceptance remain open. See docs/verification/p01-followup-worker-migration.md.

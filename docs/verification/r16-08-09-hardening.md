# R16.8–9 corrective verification

Local Python 3.13.5 pytest execution in /tmp/vs-r169: 32 passed in 0.37s; then 34 passed in 0.35s. These are fixture-suite totals, not full-project or cumulative counts. Local sources matched GitHub blob hashes:
- migration_manager.py 7a927da2e48f9b5d6070106d64263fad99defc88
- recovery.py 356b14ba8b925f981bde783973bec800e52cbfb0
- skill_recovery.py b64acb04369b7f7127decc759bb790859bb410fa
- test_r16_hardening.py 6de7e75d982d73bbf4006a0965535560acfe720d
- test_skill_lifecycle_isolated.py 6e999980d73f0e3479e275245a34fd65ad3002ea

New tests reject migration history gaps, invalidate restored AI authority and credentials even when the database had no service credential row, verify historical rollback and reject rehashed rollback provenance tampering, and validate partial skill schema histories. Local fixtures include minimal upstream helper modules and simulated evidence, not a complete app checkout. Backup source is unchanged in restoration tests. Restore now pauses AI, disables AI administrator and expires database service credentials, intentionally preventing environment fallback; operator must rotate credentials and explicitly re-enable AI. Historical reviews are revoked even before the installation schema exists. No full historical backup restoration test or production recovery drill completed.

CI at latest tested source commit 03f8e13fc209e3b844e277a6302d57a906c1b0f9: [{"id":46307285508,"status":"completed","conclusion":"failure"}]. Prior run 46306683597 all five jobs failed. No full app startup; Flask missing locally; live model/network/browser/staging and encrypted dual-copy backups unverified. R16 acceptance and main merge remain blocked.

# Part 20 — Deployment probe and authenticated correction regression

Main branch commits 2fddcabd3838dfd2153443635759cbd50981560c, c4101ed5328befc639f8c6947f77063647d101e9 and 2051b323985b048d28547a534b182ad12de44293.

## Implemented

- Add a packaged worker smoke probe that requires Linux, optionally checks the service UID, verifies bounded text transformations and Unicode, and rejects unsupported operations and policy violations without accessing any application database.
- Staging CI now executes that probe inside both deployed app and messaging worker containers with the Dockerfile service identity UID 10001.
- Extend the authenticated skill lifecycle HTTP test to start from a failed artifact, exercise the correction route with a simulated model response, reject stale report digests and unauthorized users, verify parent linkage and preservation of the failed report, and require fresh human approval before installation.

## Measured local evidence

In /tmp/vs20accept:
- python -m pytest -q tests/test_installation_fixture.py tests/test_skill_process.py tests/test_full_migration_upgrade.py tests/test_research_migration_integration.py: **39 passed in 4.77s**. This combines the 16 selected isolated installation/policy/recovery fixture cases, 13 real worker regression cases and 10 migration/backup cases. The seeded fixture includes mocked research evidence and extracted upstream helpers; not a complete repository checkout or application suite. These are reruns of existing cases, not 39 new tests.
- Exact Git blob hashes verified for staging_skill_worker.py 25c4047860589f30d2216491a148141a2f346b28, skill_process.py b7c25ecf059231a43063190531559a4af1e34f51 and skill_worker.py 23bfcd8caa39ad1fc1b165a6893ea16ad3cca98e.
- python - --require-uid 0 < tests/staging_skill_worker.py: exit 0.
- setpriv --reuid=10001 --regid=10001 --clear-groups --no-new-privs python - --require-uid 10001 < tests/staging_skill_worker.py: exit 0. Both print "Packaged restricted skill worker smoke checks passed". This is a local nonroot process test, not a Docker execution or production deployment.
- The authenticated correction HTTP regression is committed but not executed; its model response is simulated, not live inference.

## Remaining acceptance gates

Docker and Flask are unavailable locally. CI for 2051b32: verification 46366480534, compatibility 46366480495, runner diagnostic 46366480530 all completed failure. No independent failure diagnosis for these runs. Full authenticated HTTP, real browser, live model and deployed container execution remain open. Part 20.5 and 20.10 remain unchecked. No live user data was accessed or modified; no broadened execution authority.

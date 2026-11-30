# Part 20 — Persistent skill restrictions

Source commit edeb6ceec2b8f85e896cb311bf512fd40d7f8927. Regression follow-up 3440e62125be97fd6bb3b68f511ccd591ff61f42. Main branch.

## Implemented

- Add migration 015, with one policy per owner and skill name. Backfill existing installations with the previous bounded runner defaults (four operations, 4096 input characters and 16384 output characters). New skills receive those same defaults on first installation.
- Admin-only GET/PATCH /api/research/skill-policies/<name>. Updates require explicit confirmation and the current revision, reject unsupported operations and limits above built-in bounds, and atomically disable every installation of the affected skill. Explicit reactivation is required.
- Enforce policy operation allowlists during installation, reinstallation, activation, inventory checks and execution. Check input and final output character limits during execution. Intermediate work remains subject to the original runner's fixed limit.
- Missing policies for existing installations are rejected, not silently reset. Policies survive new versions and rollback because they are keyed by owner and skill name. Recovery checks stored policy structure and references, and detects a missing policy table when migration 015 is recorded.
- Existing exact approval, active Main Admin, paused control and disabled-by-default installation requirements remain intact. Policy updates cannot grant filesystem, network, subprocess, package installation or arbitrary-code capability. An explicitly confirmed Admin update may loosen a previously narrowed policy only within the built-in limits.

## Actual local verification

Local /tmp/vs20policy, Python 3.13.5, pytest 9.0.2: python -m pytest -q tests/test_installation_fixture.py — 13 passed in 0.10s, including eight prior isolated installation/security tests and five new policy lifecycle cases. New cases cover revision conflict and actual execution limits, missing policy denial, Admin and recovery policy validation, migration backfill, and policy preservation through a fresh rollback and installation.

The exact Git blob hashes matched migration 015 (cbf3415b2ca25ed64f90050992fdd8edec78abf6), skill_policies.py (9ce4433a552c1b9732c2a1bc8fbac47b40053895), skill_capabilities.py (247995ee9613a279752b62d2c1e2aa8c00621a87), skill_installation.py (e1b7b4b0a5aed620458e73f35d6843caef0b0d0a), and skill_recovery.py (60cb7fa298376209f4f4d1fd5a462bd06db2c791). Used actual SQL files 006, 010–013 and 015, existing isolated seeded fixture with synthetic auth/control schema, partial upstream modules and mocked research evidence. Full repository test suite not run. The migration test exercises 015 backfill on populated installation records, not the entire 001–015 migration sequence. Updated migration-count and HTTP authorization regression expectations are committed but not executed.

## Remaining gates

- Actual HTTP and browser policy management integration, full migration 001–015 upgrade and full backup/restore tests.
- Full application and live AI verification; CI at edeb6ce: verification 46356499893, compatibility 46356499879 and runner diagnostic 46356499999 completed failure. Prior billing restriction unresolved; latest failure cause not independently established.
- The policy controls only bounded declarative text operations. It is not a general-purpose operating-system sandbox, and configurable limits are character counts rather than hard CPU/memory/time quotas. General isolated execution architecture remains pending.
- Current policy and revision are persisted; an append-only history of old policy values is not implemented. Policy structure validation is not authentication against a privileged database writer.
- Part 20.3 restricted policy source milestone is checked; 20.4, 20.5, 20.9 and 20.10 remain open. No final acceptance or production certification.

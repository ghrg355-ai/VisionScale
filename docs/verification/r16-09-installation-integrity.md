# R16.9 installation integrity

Actual local execution in /tmp/vs-r1610: python -m pytest -q — 36 passed in 0.37s (34 prior fixture tests and two new tests). Local changed files match GitHub blobs:
- private_ai/learning/skill_installation.py b61b2e522a0e8d29c3e1172eb749e07fbc79ad8e
- tests/test_skill_lifecycle_isolated.py 1f0547a4791b80aa152795a68b4e2199ec97d891

Activation and execution now validate installed skill name against its proposal; inventory returns effective enabled status by rechecking current approval and artifact bindings for enabled rows. This does not rewrite stored flags on inventory reads. Test cases reject a tampered installation name and a superseded proposal. Local suite uses minimal upstream helper modules and seeded/mock research evidence, not the full application.

CI run 46307531487 for 81af82617b7c2b5851c16ba5628bbd4882d0accc: all five jobs failed. Root cause remains unresolved. Full app, live services, browser, deployment and production recovery acceptance are not established. No main merge.

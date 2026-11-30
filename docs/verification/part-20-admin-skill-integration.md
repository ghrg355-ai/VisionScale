# Part 20 — Admin skill-management integration

Main branch source commit f58845c5aaa97ea926b7a4b47a6dbcf6f53c29d1; HTTP regression expansion 7b2a26f4e8b59ab4400c34643c836c1287881357.

## Implemented

- Private assistant panel for installed-skill inventory, installation by proposal/review ID, enable/disable, policy inspection and audit history, restrictive policy edits, and explicit execution.
- Every state-changing action requests explicit human confirmation; policy changes include the inspected revision and explain that installations will be disabled. Changing skill name invalidates inspection; successful save requires a fresh inspection.
- Same-origin API requests, existing X-Vision-Request header for writes, no-store requests and safe textContent rendering. Existing backend Admin authorization and policy checks remain authoritative.
- JavaScript syntax and simulated-control regression added to both verification and compatibility workflows.
- Existing authenticated lifecycle HTTP test extended to cover policy creation, history, unauthorized user, missing confirmation, unsupported capability, stale revision, deactivation, explicit reactivation and policy input/output denial.

## Measured verification

Local /tmp/vs20ui: node --check apps/static/assistant/js/skill-management.js and node tests/assistant_skill_management.cjs both exited 0. Actual output: skill management controls passed. Exact Git blob hashes match JavaScript b3c6b06eb4d1b807f7d1bc905c75790ee40cf59f and test b3f9a8ff60daa860b38cc362e5cb631dfe0c6852. Simulated DOM and mocked HTTP responses, not live browser or real HTTP execution.

Independent rerun of worker/policy suite in /tmp/vs20runtime: 28 passed in 4.57s. Separate original correction fixture /tmp/vs20lineage: 13 passed in 0.08s. An attempt to run all copied fixtures together again produced 12 setup errors due to incompatible old synthetic auth schema; these are not a combined full-application pass.

## Open acceptance gates

Full HTTP lifecycle regression not executed: Flask is not installed locally. Real browser, live model, full migration and deployment verification remain pending. Latest inspected CI at 33db5d4: runner diagnostic 46359017294, verification 46359017332, compatibility 46359017329 all completed failure. Earlier billing blocker unresolved; no independent diagnosis of these individual failures. No new execution privileges or arbitrary-code support. Part 20.5 and 20.10 remain unchecked until complete integration and acceptance evidence exists.

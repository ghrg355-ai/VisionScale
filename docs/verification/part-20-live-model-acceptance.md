# Part 20 — Live skill lifecycle acceptance readiness

Source commits ae03a7070a5ec96800db57dfd4464423ca6d7781 (live test), 89d3dc7f2bf184cf4efcaa289cae225400e35943 (CI), b23b38c39370bab9220177e3570b19bcff9b9869 (decoder error handling), 698cbfd9a85573129e8bdf93a7e5183dec7828f6 and 21f4e3e7d4200328cc15ecd864f0e90a9d3d65dc (regressions).

The live acceptance script uses the configured Ollama model and an ephemeral application DB. It requires a model-generated proposal, failed deterministic artifact, model-generated correction preserving acceptance cases, passing correction report, separate explicit test-admin approval, disabled installation, explicit activation, actual restricted worker execution, and revocation. No model substitution, automatic approval or arbitrary-code execution. The workflow invokes the script after existing live-model checks. A model that produces an invalid or unsuccessful correction fails this acceptance gate. Browser inventory/denial and staging worker checks were added in earlier commits.

Correction decoding now translates RecursionError into a validation failure. Other invalid nested artifacts remain rejected by the existing declarative validator.

## Measured local checks

- /tmp/vs20accept: selected combined installation, worker, migration and recovery regression rerun: 39 passed in 4.73s.
- /tmp/vs20lineage: separate correction fixture plus repository correction unit tests: 16 passed in 0.09s. Exact hashes: skill_correction.py 0d0c82bed4ee4a2ca06d139391e437d10ba77fa9; test_skill_correction.py c06123b80485492ba6a8f3469130e83c9a6f9c16. Initial new regression expected a specific nesting error on a 5000-level JSON array, but the local Python decoder parsed it and the artifact validator rejected it instead: 14 passed, 1 failed. Updated the test to assert rejection regardless of decoder implementation, and separately simulate the RecursionError path. No acceptance condition permitting invalid artifacts was relaxed.
- The two suites are distinct fixture-based runs, not a full checkout/application pass.

## Acceptance blockers

Flask import fails locally; Docker and Ollama executables were not found. Live model, full authenticated HTTP, browser, deployed containers and final CI have not been executed successfully. CI at 21f4e3e: compatibility 46368729641, runner diagnostic 46368729653, verification 46368729663 all completed failure. Earlier billing blocker remains unresolved; specific current failure cause not independently verified. No production deployment or user DB modification. Part 20 remains 8/10 checked source milestones; 20.5 and 20.10 stay open. All planned acceptance-test categories now have source coverage, not proven comprehensive acceptance. Further progress on these runtime gates requires a functioning test runner with dependencies and model.

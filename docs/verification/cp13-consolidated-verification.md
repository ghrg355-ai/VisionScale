# CP13.14 — Consolidated compatibility verification

Date: 2026-11-29

Tested revision: `218b29cb4497948df05dd5b6025923db54f7a9a7`.

The exact repository blobs were reproduced locally and verified with `git hash-object`:

| File | Git blob SHA |
| --- | --- |
| tests/compatibility_modules.cjs | dd227238998b4fba6e83ba0d12921e3e6ed6053a |
| tests/pwa_worker.cjs | 987fe7783a4b59a83d2c326ae0f70cb41147d874 |
| apps/static/shared/pwa/sw.js | 2197ff1b4f943366d9591bdd54c64acd700030e1 |
| apps/static/shared/js/processing.js | 2e19f5365934c03a705e7aca6e03a2d8106a60cf |
| apps/static/shared/js/workload.js | ac242e7593ddd6a05210c61df81ee592f0606abe |
| apps/static/shared/js/network.js | c1aebcbddc06f58a4e1895870897a277f6487b8d |

Node v22.16.0 execution results:

- `node --check tests/compatibility_modules.cjs`: exit 0.
- `node tests/compatibility_modules.cjs`: exit 0, Compatibility module smoke checks passed.
- `node tests/pwa_worker.cjs`: exit 0, PWA worker smoke checks passed.

These are simulated browser API tests, including GPU cleanup, constrained-device profiles, retry and cancellation, same-origin GET restrictions, and network-only worker offline response. They do not establish physical GPU performance or real browser compatibility.

GitHub Actions runs `46281449541` and `46281449490` both report failure. Root cause remains unconfirmed. No test assertions were weakened.

## Open acceptance gates

- Successful full Python and browser CI, with accessible diagnostic results.
- Actual Chromium, Firefox and WebKit execution, viewport, orientation, keyboard and touch assertions.
- Actual HTTP icon endpoint tests and browser PWA installation/cache verification.
- Physical device performance and accessibility verification; actual NPU/TPU workloads are not implemented by the shared adapter.
- Integration of shared adapters into actual media workloads and resumable transfers remains separate work.
- Public and user panels are not covered by these private-panel checks.

CP13 remains open; CP14 final acceptance is not granted. Do not interpret 12 of 14 roadmap steps addressed as a verified compatibility percentage.

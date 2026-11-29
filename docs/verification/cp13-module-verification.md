# CP13.6 — Independent compatibility module verification

Date: 2026-11-29

Verified revision: `eac3c09202b56edcdf537735cb28a00746f70648`.

Four files retrieved from the private repository were reproduced in an isolated local test directory. `git hash-object` matched the repository blob SHA for every file:

| File | Git blob SHA |
| --- | --- |
| tests/compatibility_modules.cjs | 0f30a286ac791e472b1bb501883e95914647e69f |
| apps/static/shared/js/network.js | c1aebcbddc06f58a4e1895870897a277f6487b8d |
| apps/static/shared/js/processing.js | 2e19f5365934c03a705e7aca6e03a2d8106a60cf |
| apps/static/shared/js/workload.js | ac242e7593ddd6a05210c61df81ee592f0606abe |

Node.js v22.16.0. `node --check` passed on all four files. `node tests/compatibility_modules.cjs` exited successfully and printed `Compatibility module smoke checks passed`.

Scope: CPU fallback, simulated GPU callback and cleanup, ordered workloads, cancellation, cross-origin rejection and simulated successful same-origin read. Browser APIs and network/GPU operations are mocked by the smoke test; this is not an actual browser, GPU hardware or deployed-service verification.

GitHub Actions runs 46280134707 and 46280134735 reported failure. The full CI cause is unresolved; this local verification does not substitute for it. CP13 remains open and CP14 acceptance is pending. No assertions were weakened.

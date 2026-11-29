# CP13.6 — Local compatibility smoke verification

Date: 2026-11-29

Source commit: `eac3c09202b56edcdf537735cb28a00746f70648`.

Four files were copied from the private repository into an isolated local runtime. Their Git blob hashes were checked with `git hash-object` against the repository's returned hashes before execution.

| File | Git blob SHA-1 |
|---|---|
| apps/static/shared/js/network.js | c1aebcbddc06f58a4e1895870897a277f6487b8d |
| apps/static/shared/js/processing.js | 2e19f5365934c03a705e7aca6e03a2d8106a60cf |
| apps/static/shared/js/workload.js | ac242e7593ddd6a05210c61df81ee592f0606abe |
| tests/compatibility_modules.cjs | 0f30a286ac791e472b1bb501883e95914647e69f |

Runtime: Node.js v22.16.0. `node --check` succeeded for all four files. `node tests/compatibility_modules.cjs` exited zero and printed `Compatibility module smoke checks passed`.

Scope: mocked GPU and network behavior, CPU fallback, cleanup, ordering and cancellation. This is not a physical GPU, live network, full browser or end-to-end application test. Both CI workflows for the source commit reported failure (runs 46280134707 and 46280134735). CP13 and CP14 remain open. No production acceptance is claimed.

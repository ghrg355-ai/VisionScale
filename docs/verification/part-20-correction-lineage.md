# Part 20 — Correction ancestry and recovery follow-up

Commit c7643189c0a2bb535c7d29b0504b495ea3b572f4 persists the parent test ID and exact report digest inside each new correction report. The existing report hash includes this metadata. On retrieval, deterministic test verification is retained and correction ancestry is checked in a consistent SQLite snapshot. Each ancestor must be a failed test for the same owner, proposal ID, proposal digest and unchanged original cases. Missing parents, incorrect parent digests, cycles and histories deeper than 16 corrections are rejected. The limit is checked before invoking the model. Existing reports without correction metadata remain readable; historical pre-change correction links cannot be inferred. No migration or new execution permissions introduced.

The existing recovery verifier invokes get_test_run for every persisted test, so the new checks apply to historical recovery validation. New repository regression tests (129bb7b11231cab1fcdfcd2634f8ae065f00fcb5) cover parent presence, rehashed invalid ancestry, cycles, depth and recovery. The full repository regression suite was not run.

## Actual local result

In /tmp/vs20lineage: python -m pytest -q — 13 passed in 0.08s (previous nine correction fixture cases plus four ancestry cases). Exact Git blob matched skill_test_store.py ade63884a36e89c4ad8f11ed2b30d12ceb30a111, runner c12bf18193ddbf83a9a7b3748dc8a83d78dd9707, evaluator b601b979a8f239ede997a02d54b8e3c19676129f and report verification 2d29103cf9234b837da983666d61a495588b022e. Used simulated model callback, minimal SQLite schema and synthetic auth/proposal/evidence dependencies. Tested missing parent, changed parent digest, self-reference, and limit at depth 16. The isolated fixture is not a full recovery test or live-model test.

## Limits

Part 20 final acceptance remains open. The digest is an integrity check, not cryptographic authentication against a privileged database writer who can replace all records and hashes. No claims of general arbitrary-code isolation, complete production security or live model verification. Earlier CI failures and other acceptance gates remain unresolved.

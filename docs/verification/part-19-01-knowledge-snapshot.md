# Part 19.1 — Knowledge retrieval consistency

Status: source implemented; partial verification only.

- Existing exact claim span, source hash, report digest and citation validation retained.
- Commit 2f78fa324acb97392a83af4e3110f1ecc90493e1 wraps evidence_snapshot and search_reviewed in the existing read_snapshot context. Nested reads retain the caller's transaction. Standalone reads release their transaction on success or exception.
- Commit 96fe26000ecbc7e81755eed3d3ae0c1300edb1c5 adds five repository regression tests: normalized-equivalent content tampering, citation tampering, caller transaction preservation, concurrent knowledge/evidence retrieval and concurrent draft/evidence retrieval.
- Executed a separate local SQLite WAL fixture suite against the exact existing read_snapshot helper (blob d751af1147091ca4741cf4bda09272de4f0ef5da): 4 passed in 0.07s. It checks nested consistent reads, caller transaction preservation, exception cleanup and exception behavior in an existing transaction.
- The isolated fixture suite does NOT execute the updated knowledge module or the five committed repository regression tests. Full checkout and Flask dependencies were unavailable locally. No fresh CI success established; prior billing restriction remains unresolved.
- No schema migration, model training, permission expansion, production deployment or automatic promotion introduced.

## Next
Part 19.2: knowledge categorization and retrieval filters; inspect existing authorization and historical version semantics before changing them. Full Part 19 acceptance remains pending.

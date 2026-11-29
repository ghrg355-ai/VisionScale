# R06.2 — Claim extraction verification

Date: 2026-11-29

The following repository files were retrieved, reproduced in an isolated local directory, and checked with `git hash-object`:

- `private_ai/research/claim_extract.py`: `06dabaf1c753f107efdc314dec4eed466b6c84f7`
- `private_ai/research/source_credibility.py`: `04be9e7cd3fba8507b543ba1df376827d549dbac`
- `tests/test_research_claim_extract.py`: `8b4f8bcb5752b982b4eb24b804c7cd4622f7197e`

Python 3.13.5. Command: `python -m pytest -q tests/test_research_claim_extract.py`.
Observed result: `5 passed in 0.05s`; process exit 0.

Scope: exact quote offsets and deterministic IDs, integrity mismatch rejection, Bengali sentence boundaries, question filtering, source/total candidate caps, and retention of malicious-looking text as untrusted data. The tests did not execute webpage instructions or access the network. The module selects candidate sentences heuristically, not verified factual claims. It may include opinions or instructions and miss other claims. The cap is 12 per source and 60 total per report. Full application integration, live research, semantic claim assessment and CI are not verified by this run.

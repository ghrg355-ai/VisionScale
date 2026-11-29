# R05.4 — Multi-source research verification

Date: 2026-11-29

Tested revision: `f05e164c27b9908d051dde0e5b01dd875bcbbb6d`.

The following six files were retrieved, reproduced in an isolated local directory and verified with `git hash-object`:

| File | Git blob SHA |
|---|---|
| private_ai/research/evidence_compare.py | 26b1a6c6d3f8f4ce4da6a3d5299efaa65fc57fae |
| private_ai/research/html_extract.py | a1d89a70b0d9f88e4aa4fbe0075312085d339ea1 |
| private_ai/research/multi_source.py | 3b83e4209feac8d36ff02dc10c032a8c666934b1 |
| private_ai/research/search_provider.py | b544e3cfa9a7014af56c42959151b3988a841f35 |
| tests/test_research_evidence_compare.py | 60b0f4f7db6307d9141a4a2c53e71344e5dca663 |
| tests/test_research_multi_source.py | 6a53446d2a3439534db0ae2e70e2f7f2f56beb96 |

Python 3.13.5, pytest 9.0.2. Command: `python -m pytest -q tests` in the isolated directory containing only the two listed test files. Observed exit 0: `14 passed in 0.07s`.

Offline regression scope passed: query interleaving, provenance, duplicate URLs/text, partial failure recovery, bounds, untrusted input, lexical overlap, hostname comparison and independence uncertainty. No assertions changed. No real network calls were performed.

GitHub Actions run `46282706570` reports failure. Full CI and live provider/retrieval integration remain open. The offline R05 regression gate passes; deployment acceptance is withheld. R06 may proceed on the private AI development branch. Evidence comparison is not proof of factual correctness or independent ownership.

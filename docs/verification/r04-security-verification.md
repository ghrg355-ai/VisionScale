# R04.4 — Research retrieval security verification

Date: 2026-11-29

Tested revision: `77ee67d93d7691a9b65b5da10cf1b9d450f1da24`.

The three retrieved files were reproduced in an isolated local test directory and matched their Git blob SHA using `git hash-object`:

- `private_ai/research/html_extract.py`: `a1d89a70b0d9f88e4aa4fbe0075312085d339ea1`
- `private_ai/research/web_fetch.py`: `47fa0d8928da3e81668516b07b2b8c793d80a443`
- `tests/test_research_web_fetch.py`: `428fd0212fe061c06b9fa68cfdeba343dcedf0ac`

Python 3.13.5; pytest 9.0.2.

Command: `python -m pytest -q tests/test_research_web_fetch.py`

Observed result: `28 passed in 0.08s`; exit 0. No assertions changed.

Scope: URL and IP validation, simulated mixed DNS response, redirect revalidation, HTML extraction, size and content restrictions, and mocked TLS connection IP pinning and hostname selection. No external network connections were made by these tests.

The offline regression gate passes. Full R04 deployment acceptance remains open: actual public HTTPS and certificate validation, supervised worker wall-clock deadline, outbound network isolation, and full CI. R05 may proceed on the development branch without enabling unrestricted live retrieval in production.

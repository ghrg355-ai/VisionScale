# Master skill audit and integration — batch 01

Date: 2026-12-04. Baseline: 22775b51b4bd94cc77e77a217de9dea1cca06f9f.

## Scope

The Markdown catalogue contains 1000 entries and 323 distinct linked candidate URLs (exact URL deduplication, no assumption that URLs represent distinct projects). Four upstream code-licence documents were checked; 40 catalogue rows reference at least one of these four exact source URLs. This is partial source review, not 40 fully audited skills. All 1,000 per-skill version, dependencies, model/data licence, compatibility, usage rights, implementation and runtime acceptance decisions remain open until evidence is recorded.

| Candidate | Upstream code licence evidence | Rows with exact candidate URL |
|---|---|---:|
| [Transformers](https://github.com/huggingface/transformers/blob/main/LICENSE) | Apache-2.0 | 13 |
| [Pydantic AI](https://github.com/pydantic/pydantic-ai/blob/main/LICENSE) | MIT | 10 |
| [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | MIT-CMU per upstream main text; pinned installed version not audited | 11 |
| [Sentence Transformers](https://github.com/huggingface/sentence-transformers/blob/main/LICENSE) | Apache-2.0; catalogue uses earlier UKPLab repository address | 6 |

These are upstream moving-branch checks, not version-pinned reviews or legal clearance. No external code or weights downloaded or installed. Before adoption, pin a commit/release; verify actual licence, notices, model weights, data rights, transitive dependencies, vulnerabilities and runtime compatibility; compare alternatives; obtain approval. Custom implementation entries require internal review rather than third-party licence attribution.

## Implementation scope

- Existing 400-entry D-series target catalogue and its four-operation bounded_text_v1 runner are preserved.
- Add a local read-only parser for the 1,000 AI-series Markdown entries, sequence, department count and target levels. No new execution authority, external fetch, installation or generated code.
- Existing authorised capability contract exposes only validated master catalogue counts; full records available to trusted application code through load_master_catalog. No new public route. Docker copies the catalogue.
- AI-481 Unicode normalisation: add focused tests for existing NFC-only operation and its negative arbitrary-code case. This is partial implementation evidence, not complete Unicode/ICU mastery. No new external dependency.
- Test actual catalogue, malformed input, missing file, mutation isolation and unchanged legacy authority. CI and local execution must be independently recorded; source commit alone is not acceptance.

## Next

Complete pinned-source audits in batches and map each master ID to existing runtime capability or a new approved implementation. Do not automatically map similar names or change legacy IDs. Record test execution, deployment and individual approval before marking an item complete.

# Private AI engineering experiment tracker

Updated: 2026-12-06

Scope: local LLM inference, independent and shared memory, approval-based tool execution, and controlled self-learning. These EXP identifiers are local to this tracker and do not modify the unrelated skill research identifiers.

## Progress

- User-reported checked: 1 of 12 (8.33%).
- Unchecked: 11 of 12 (EXP-001 in progress; 10 others pending).
- Independent formal acceptance: not established. EXP-002 is checked as supplied by the user; runtime evidence, model configuration, and CI results have not been independently verified for this tracker.

## Checklist

- [ ] EXP-001 — Local inference benchmarking: Compare 4-bit, 5-bit and 8-bit models.
- [x] EXP-002 — Concurrent AI inference: Run both personalities against one inference backend.
- [ ] EXP-003 — Memory isolation: Attempt unauthorized cross-personality retrieval.
- [ ] EXP-004 — Shared knowledge: Verify authorized knowledge exchange.
- [ ] EXP-005 — Memory poisoning: Reject untrusted instructions stored as knowledge.
- [ ] EXP-006 — Approval integrity: Reject modified or expired approved requests.
- [ ] EXP-007 — Worker authorization: Revoke permissions before queued execution.
- [ ] EXP-008 — Sandbox security: Verify network and filesystem restrictions.
- [ ] EXP-009 — Knowledge correction: Replace inaccurate facts without losing version history.
- [ ] EXP-010 — LoRA fine-tuning: Compare base and adapted model accuracy.
- [ ] EXP-011 — Catastrophic forgetting: Retest existing skills after training.
- [ ] EXP-012 — Recovery testing: Restore the previous verified model and configuration.

## EXP-001 progress

Initial source audit, benchmark runner and standalone hardware/GGUF manifest preflight implemented; seven preflight regression tests and earlier synthetic runner smoke tests passed. Qwen2.5-1.5B-Instruct is the proposed benchmark candidate; pinned upstream revisions and approved artifacts remain pending. Phase 03 implements mandatory runner-manifest and executable hash binding, configurable model order and complete-report publication; eight mocked orchestration tests passed. Real integration, CI, provenance and resource measurements remain pending. Live Q4/Q5/Q8 measurements blocked by missing local runtime and approved model artifacts. See [EXP-001 implementation record](EXP-001_LOCAL_INFERENCE.md). The checkbox remains unchecked.

## Evidence and acceptance

For each experiment record the tested commit, environment, model/version, test procedure, expected and actual results, relevant logs or CI run, and reviewer decision. Preserve failed results and distinguish user-reported completion from independently verified acceptance. Use synthetic data for isolation and poisoning tests.

Next: verify EXP-002 evidence and execute EXP-001 benchmarking; prioritize EXP-003 through EXP-008 security gates before enabling expanded capabilities.

Repository remains private. Preserve the single Admin/Male AI/Female AI conversation workspace, equal approved AI capabilities, independent private memories, and controlled shared knowledge. No package installation, permission expansion, model training, or production deployment is authorized by this documentation update.

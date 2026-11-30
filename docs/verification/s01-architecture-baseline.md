# S01 — Architecture and repository baseline

Audit date: 30 November 2026. Inspected main commit 402392a07ae2fc77a7701ddb6d12b1e4b1af9634. Scope: requirements and source-tree inventory, not executable acceptance.

## S01-W01 — Inventory
Recursive Git tree returned 468 blobs, 54 tree entries (directories), not truncated; 16 SQL migrations (001–016) and four workflow files. Counts refer to the inspected baseline before this report. Reviewed master requirements, common communication specification, technology matrix, checklist, requirements.txt, requirements-deploy.txt and compose.yaml. Active scope: private local-first Admin/AI; public and commercial features deferred, reusable source preserved.

## S01-W02 — Identity architecture
Requirements agree on one human Admin and one delegated AI service identity, two equal personalities with shared model weights where practical and distinct contexts. Source candidates: security/admin_hierarchy.py, security/authentication.py, security/private_scope.py, security/route_policy.py, private_ai/personalities/registry.py, private_ai/models/private_ai.py. Runtime singleton, effective parity and service authentication remain S02/S03 acceptance tasks.

## S01-W03 — Communication and approval architecture
Requirements agree on one common timeline for all three participants; no separate AI communication interface; direct peer messages persisted, Admin reviews AI-initiated research before execution, separate implementation approval after research, cross-personality implementation, explicit activation. Source candidates: private_ai/personalities/common_chat.py, backend/controllers/messaging_controller.py, backend/repositories/message_repository.py, backend/services/messaging_service.py, backend/services/streaming_service.py, apps/assistant/templates/assistant.html, apps/static/assistant/js/assistant.js. Legacy personality workspace source remains; migration and route review are S04 tasks. Research and skill proposal modules are reusable, not proof of the required two-stage approval lifecycle.

## S01-W04 — Technology baseline
requirements.txt declares Flask, pypdf, Pillow, defusedxml, reportlab, python-docx, openpyxl, python-pptx and uharfbuzz; requirements-deploy.txt declares gunicorn. These are declarations, not verified installed versions. compose.yaml declares app, Ollama and nginx proxy; private internal network, loopback port 8443, persistent DB/model volumes, read-only app root, dropped capabilities. Controlled external research and private remote-device access require later verification/design. Retain Python/Flask/SQLite and existing JS/HTML/CSS; TypeScript, Rust, native engines and acceleration remain conditional. No hardware profile supplied; no performance benchmarks run.

## S01-W05 — Source-to-roadmap map

| Stage | Existing source candidates | Gap or next verification |
|---|---|---|
| S02 | security/, app.py, tests/test_private_scope*.py, tests/integration/test_private_route_contract.py | Runtime route/auth/worker/private staging acceptance |
| S03 | private_ai/personalities/registry.py, private_ai/models/private_ai.py, tests/test_personality_registry.py, tests/live_model.py | Live inference, shared model resource use, effective parity |
| S04 | common_chat.py, messaging/conversation repositories/controllers, streaming_service.py, assistant UI, tests/test_common_chat.py | Common history retention, legacy archive migration, runtime and browser regressions |
| S05 | private_ai/agents/multi_agent_intelligence.py, existing streaming and assistant UI | Durable peer routing, bounded collaboration, local ASR/TTS, real audio and device acceptance |
| S06 | private_ai/research/, private_ai/knowledge/, private_ai/learning/skill_proposals.py, migrations 006–010 | Preliminary review, scoped research authorization, final immutable package |
| S07 | security/admin_hierarchy.py, private_ai/learning/skill_policies.py, skill_review.py, skill_installation.py | Separate approvals, cross-personality implementation and revocation |
| S08 | private_ai/learning/skill_worker.py, skill_test_runner.py, skill_recovery.py, private_ai/tools/tool_execution.py | General restricted staging, code workspace, independent verification, activation and rollback |
| S09 | private_ai/{reasoning,mathematics,planning,learning,knowledge}, automation/, multimedia/, backend/services/document_parser.py, generated_render.py | Dynamic capability registry, authorized OS adapters, generative media and full integration |
| S10 | compose.yaml, Dockerfile, infrastructure/nginx/nginx.conf, apps/static/shared/pwa/ | Windows/Linux installers, offline bundles, hardware/model management, benchmarks |
| S11 | database/recovery.py, scripts/database/backup.py, tests/integration/test_recovery.py | Full protected backups, restore, retention, private source sync |
| S12 | tests/, .github/workflows/, docs/verification/ | Full live model, browser, security, offline and deployment acceptance |

Map is based on path inventory and reviewed requirements/configuration; source bodies were not exhaustively audited. No destructive changes, dependency installations or runtime tests in this stage.

## CI blocker
Latest inspected main runs for baseline: verification 46472946572 failure; runner diagnostic 46472946550 failure; compatibility source checks 46472946551 failure. Root cause not established by this audit. Do not claim current tests pass; inspect job details in S02 and restore verification environment before acceptance.

## S01 closure
All five work packages complete within documentation/inventory scope. Preserve S02–S12 statuses. Next S02-W01: inspect singleton bootstrap, route registration and existing private policy tests, then fix and verify as needed. S03/S04 must be verified before S05. Existing public source retained inactive per requirements; actual route restriction still needs acceptance.

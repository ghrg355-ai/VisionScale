# VisionScale Pro — Detailed development and implementation guide

Status: planning document; not a new implementation or acceptance claim. Preserve S01–S12 IDs and existing checklist statuses. Substeps below are work packages, not replacements for existing S05.1–S05.8 or S09.a–e gates. Source remains private on main. Start with existing source audit, not a greenfield rewrite.

## Development procedure for every work package

1. Read current main HEAD, requirements, checklist, source and prior evidence; identify dependencies and exact acceptance criteria.
2. Inspect existing code, schema and tests; reproduce current failures. Record baseline and proposed changes.
3. Implement the smallest complete source change using the suitable technology; preserve compatibility and additive migrations. Do not add speculative dependencies.
4. Add positive, negative, security, cancellation/recovery and regression tests as applicable. Run tests in an actual supported environment; distinguish unrun tests from passed tests.
5. Review permissions, privacy, licenses, resource use, migration and rollback. No secrets or private conversations in GitHub.
6. Commit source, tests and documentation to private main with expected-head protection; verify remote commit and CI. If CI cannot execute, record blocker and leave acceptance open.
7. Update checklist only for verified scope; record commit, test commands, results, limitations and next work package. Do not mark acceptance based on source presence.

## Work packages

### S01 — Requirements and architecture

Baseline: documentation/inventory scope complete; [S01 baseline audit](verification/s01-architecture-baseline.md). Runtime acceptance remains in later stages.

- [x] S01-W01 — Inventory current source and requirements; reconcile active and deferred scope.
- [x] S01-W02 — Document singleton Admin and dual personality architecture.
- [x] S01-W03 — Document common communication, research and implementation approvals.
- [x] S01-W04 — Document technology selection, capability expansion and acceptance targets.
- [x] S01-W05 — Map existing files and migrations to requirements; record gaps without deleting reusable source.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S02 — Private foundation and authentication

Baseline: partial; W01–W05 reviewed, atomic bootstrap implemented and 97 isolated tests passed, including all 17 actual SQL migration replay cases; service-credential, unused-approval revocation, queue authority and migration integrity checks added; full runtime acceptance open. [S02 evidence](verification/s02-private-scope.md).

- [ ] S02-W01 — Audit existing route map and singleton Admin bootstrap.
- [ ] S02-W02 — Verify session, CSRF, service identity and capability authorization.
- [ ] S02-W03 — Disable public registration, public downloader and commercial routes without destructive migration.
- [ ] S02-W04 — Validate local configuration, secrets and database migration integrity.
- [ ] S02-W05 — Test revocation, rate limits, HTTP routes, workers and private staging.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S03 — Dual AI intelligence

Baseline: Partial; acceptance open.

- [ ] S03-W01 — Audit existing personality registry and common model integration.
- [ ] S03-W02 — Verify Male/Female immutable identities and equal effective tool permissions.
- [ ] S03-W03 — Share model weights while isolating inference contexts and resource budgets.
- [ ] S03-W04 — Validate local Ollama inference, model selection, streaming and cancellation.
- [ ] S03-W05 — Run regression, live model and authorization tests.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S04 — Common communication and memory

Baseline: Partial; acceptance open.

- [ ] S04-W01 — Audit existing common chat source and fix schema/queue/route regressions.
- [ ] S04-W02 — Persist sender/recipient and shared transcript; preserve old exchanges without invented attribution.
- [ ] S04-W03 — Implement common history retention, search, archive and private note isolation.
- [ ] S04-W04 — Verify authenticated queue, SSE replay, idempotency and revocation.
- [ ] S04-W05 — Test actual browsers, restart recovery and common chat acceptance.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S05 — Collaboration and voice

Baseline: Pending acceptance.

- [ ] S05-W01 — S05.1: implement peer messaging in same timeline, bounded task collaboration, Admin intervention, replay and equal routing.
- [ ] S05-W02 — S05.2: integrate local ASR and English/Bengali/Hindi evaluation.
- [ ] S05-W03 — S05.3: evaluate and integrate distinct natural local TTS voices.
- [ ] S05-W04 — S05.4: implement VAD, audio transport, echo/noise processing, interruption and stale-chunk fencing.
- [ ] S05-W05 — S05.5: responsive common chat voice console and accessible live transcripts.
- [ ] S05-W06 — S05.6: optional consent-based continuous listening and wake words.
- [ ] S05-W07 — S05.7: authenticated voice command routing through approval gateway.
- [ ] S05-W08 — S05.8: actual microphone/speaker, browser, offline, quality and latency acceptance.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S06 — Research and immutable requirements

Baseline: Pending.

- [ ] S06-W01 — Create preliminary requirement schema and review cards in common timeline.
- [ ] S06-W02 — Bind research authorization to scope, sources/tools, budgets, expiry and permission revision.
- [ ] S06-W03 — Implement controlled research adapters and evidence/provenance collection.
- [ ] S06-W04 — Implement source credibility, contradiction, license and dependency review.
- [ ] S06-W05 — Produce final reports, exact file manifests, diffs, tests, risk and rollback plans.
- [ ] S06-W06 — Version immutable proposal packages and digests; test scope changes and rejection.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S07 — Admin approvals and mutual updates

Baseline: Pending.

- [ ] S07-W01 — Implement separate authenticated research and implementation decisions.
- [ ] S07-W02 — Enforce Admin-originated research scope and no research-to-write escalation.
- [ ] S07-W03 — Bind implementation approval to target, implementer, base version and digest.
- [ ] S07-W04 — Enforce Male updates Female and Female updates Male; shared-system cooperation.
- [ ] S07-W05 — Implement pause, cancellation, revocation, expiry and audit at execution checkpoints.
- [ ] S07-W06 — Verify unauthorized operations, stale approvals, replay and policy tampering are blocked.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S08 — Controlled software development

Baseline: Pending.

- [ ] S08-W01 — Implement approved project/file workspace and code/diff review.
- [ ] S08-W02 — Add restricted staging workers and least-privilege filesystem/network access.
- [ ] S08-W03 — Integrate programming, debugging and test tools with bounded execution.
- [ ] S08-W04 — Run independent verification, security/license/dependency scans and baseline benchmarks.
- [ ] S08-W05 — Create backups and explicit activation authorization; verify rollback.
- [ ] S08-W06 — Report actual results in common timeline and verify recovery after interruption.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S09 — Intelligence and expandable capabilities

Baseline: Partial reusable source; acceptance open.

- [ ] S09-W01 — Inventory existing research, reasoning, knowledge, memory, learning and multimedia modules.
- [ ] S09-W02 — Implement capability registry with version, policy, resource limits, evidence and rollback.
- [ ] S09-W03 — Implement validated knowledge acquisition, correction and retrieval.
- [ ] S09-W04 — Integrate planning, math, coding, education, document and data tools.
- [ ] S09-W05 — Integrate permissioned computer control and scheduled automation.
- [ ] S09-W06 — Integrate image/video/audio processing, OCR and forensic reports.
- [ ] S09-W07 — Integrate licensed generation engines for image/video/music/voice/3D, authorized cloning and editing.
- [ ] S09-W08 — Implement long video scene pipelines, multilingual documents and artifact validation.
- [ ] S09-W09 — Benchmark new capabilities, equal access, resource limits and rollback; optional separately approved model upgrades.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S10 — Local installation and performance

Baseline: Pending.

- [ ] S10-W01 — Detect OS, CPU/GPU/NPU/TPU, drivers, RAM/VRAM and storage.
- [ ] S10-W02 — Select compatible local inference engines and CPU fallback.
- [ ] S10-W03 — Build Windows and Linux installers, dependency/model management and offline bundles.
- [ ] S10-W04 — Implement service start/stop, repair, uninstall and portable migration.
- [ ] S10-W05 — Profile latency, throughput, memory and quality; introduce Rust/C++ only for justified bottlenecks.
- [ ] S10-W06 — Prioritize chat/voice, bounded concurrency, lazy loading and responsive browser/PWA support.
- [ ] S10-W07 — Test clean installs, upgrades, offline operation and hardware/browser matrix.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S11 — Storage, backup and synchronization

Baseline: Partial reusable source; acceptance open.

- [ ] S11-W01 — Inventory storage and retention for messages, notes, attachments, analysis and exports.
- [ ] S11-W02 — Implement scheduled/manual backup and two protected copies.
- [ ] S11-W03 — Verify integrity, encryption/key handling, restore and corruption rejection.
- [ ] S11-W04 — Implement monthly storage reports and retention cleanup.
- [ ] S11-W05 — Implement optional approved private GitHub source synchronization without secrets or conversation data.
- [ ] S11-W06 — Test disaster recovery, migrations, rollback and interrupted synchronization.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

### S12 — Final acceptance

Baseline: Pending.

- [ ] S12-W01 — Run full unit, integration, security and real browser suites.
- [ ] S12-W02 — Verify live local models, common chat, AI-to-AI routing, voice and approval workflows.
- [ ] S12-W03 — Verify research, mutual updates, capability growth, actual tools and multimedia.
- [ ] S12-W04 — Verify Windows/Linux installation, offline operation, hardware fallback and performance.
- [ ] S12-W05 — Verify backup/restore, revocation, cancellation, accessibility and retention.
- [ ] S12-W06 — Resolve failures without weakening assertions; record exact commit and evidence.
- [ ] S12-W07 — Publish local deployment, Admin operation, maintenance and recovery manuals; formal acceptance only after all required gates pass.

Gate: implementation, applicable real tests, security review, documented evidence and rollback; preserve existing formal acceptance criteria.

## Immediate next sequence

Audit S02–S04 current source and CI; prioritize S03/S04 common-chat integration regressions, real model and browser verification before S05. Existing S02 acceptance remains open. No claim that later stages are complete. Do not start a new voice or collaboration implementation until prerequisites are verified or a documented dependency exception is approved.

## Local development and deployment guide

Prerequisites: owner-controlled Windows/Linux machine, Git, supported Python environment, existing repository dependencies, local Ollama/model, SQLite, browser and optional Docker/private staging. Exact commands must follow actual repository README, requirements and compose configuration at the implementation commit; do not invent installer commands. Use isolated virtual environment, private clone and local secrets outside Git. Inspect migrations and back up before upgrade. Run documented tests, start local services, verify Admin-only access, then test chat, voice, research and approved execution as features become available. Select acceleration only after hardware detection. Install optional engines only when required. For final release, provide reproducible tested installation commands, offline bundle manifest, checksums, service controls, restore and uninstall instructions.

## Technology policy

Python/Flask and SQLite retained; TypeScript incremental UI; existing SSE; WebRTC/Web Audio and local ASR/TTS when voice gates permit; Ollama/llama.cpp; native C++ libraries and Rust for measured hot paths; hardware-specific acceleration as supported. See TECHNOLOGY_STACK_AND_PERFORMANCE.md. Security is continuous, not deferred to final testing.

## Continuous post-release improvement

Identify gap -> common AI discussion -> Admin research review -> scoped research -> report and immutable proposal -> separate implementation approval -> cross-personality implementation -> independent tests and backup -> explicit activation -> versioned capability registry -> monitor/rollback. No automatic privilege expansion or unapproved model training. See AI_CAPABILITY_EXPANSION.md and COMMON_COMMUNICATION_WORKFLOW.md.


## External agents, plugins and skills

Integrate the approved direction in [external agent, plugin and skill integration](AI_AGENTS_PLUGINS_SKILLS_RESEARCH.md). EXT01–EXT12 are pending cross-cutting work packages; preserve existing stage gates, local-first operation and Admin authority. Candidate selection does not authorize installation or external data disclosure.


## Teaching and education intelligence

[Teaching and education intelligence](TEACHING_EDUCATION_INTELLIGENCE.md) adds EDU01–EDU10 pending work packages for verified learning-to-teaching, age and knowledge level adaptation, universal simple explanations, curriculum, assessment and multilingual educational outputs. Both personalities share approved capabilities; owner-only access and existing approval and acceptance gates remain binding.


## P01 programming foundation

Accepted within P01 programming foundation scope: 400-entry descriptive target catalog, restricted skill lifecycle and required seven-job CI matrix passed at cdbf183cc6be31fd5be846e35e2694d0687503ed. [Acceptance evidence](verification/p01-final-acceptance.md). P01–P20 remain programming work groupings; existing S01–S12, EXT and EDU gates remain binding.

## P02 — Admin authentication and permissions

- [x] P02.1 Main Admin authentication audit — targeted audit and corrections verified.
- [x] P02.2 Singleton administrator enforcement — verified within owner-only architecture.
- [x] P02.3 Session security and revocation — authentication and hierarchy mutation transaction fences verified.
- [x] P02.4 Central Private AI service identity — credential separation, rotation, expiry and revocation verified.
- [x] P02.5 Equal Male/Female AI permissions — shared delegation and operation scopes verified.
- [x] P02.6 Capability authorization gateway — server-owned scoped operations, restricted diagnostics and queued-work authority checks verified.
- [x] P02.7 Research and implementation approval security — exact hierarchy proposal/decision bindings, revision fences, research task/schedule scopes and existing bounded text skill artifact/test/review/policy bindings verified within supported scope.
- [x] P02.8 Security regression tests — Python 3.12 and 3.13 each 931 passed and 236 subtests passed; browser, staging and live-model jobs passed.
- [x] P02.9 Full integration and acceptance — accepted within implemented P02 scope at f0a42b433a0dd0d51a148487d3ebbbd9b30ac12e, CI 46627370124 passed 7/7.

[P02 initial audit](verification/p02-initial-audit.md). Existing source is reused; no new human administrators or public accounts.

[P02.1–P02.3 source and evidence](verification/p02-authentication-transactions.md).
[P02 scoped operations and verification](verification/p02-scoped-operations.md).
[P02 final acceptance evidence and limits](verification/p02-final-acceptance.md).

**Programming phase progress:** 2/20 accepted within verified scope (P01 and P02); 18 remaining (P03–P20). Next: P03 — Male/Female private AI engines. S01–S12, EXT and EDU acceptance gates remain separate and binding.

## P03 — Male/Female Private AI engines

- [x] P03.1 Existing private AI engine audit — initial source inventory and gaps recorded; see [P03 initial audit](verification/p03-initial-audit.md).
- [x] P03.2 Male AI engine configuration — fixed profile and queued live inference verified.
- [x] P03.3 Female AI engine configuration — fixed profile and queued live inference verified.
- [x] P03.4 Shared central intelligence and permissions — shared P02 gateway and regression verified.
- [x] P03.5 Model selection and routing — immutable routing and stale configuration rejection verified within supported scope.
- [ ] P03.6 Conversation and knowledge integration — scoped notes and shared conversation path exist; queued personality binding hardened; CI pending.
- [ ] P03.7 Admin–AI communication — existing authenticated messaging; further integration verification pending.
- [ ] P03.8 Engine security and failure recovery — bounded stream and immutable job personality changes authored; further recovery audit pending.
- [ ] P03.9 Integration and regression testing — new regression cases authored; CI not yet verified.
- [ ] P03.10 Formal P03 acceptance — pending all scoped requirements and CI.

P03 is in progress. No change to the 2/20 accepted programming phase count.

P03 routing follow-up: shared model resolver, stale specialized route checks at admission and finalization, explicit empty model handling, nonstream response validation and both-profile regression tests authored. [Evidence and limits](verification/p03-model-routing.md). P03.2–P03.5 remain open pending CI and live-profile integration.

P03 follow-up: immutable queued model binding, database configuration revision cancellation, streaming/finalization checks and both-profile live inference tests authored; CI pending. See [revision evidence](verification/p03-route-revision.md).

## Standing source-first development policy (owner directive)
Before every work package, inspect current private main source, tests, documentation, dependencies and prior implementation across relevant modules. Compare multiple credible upstream sources where applicable (official documentation, maintained upstream GitHub repositories, releases and security advisories). Prefer existing working components; update or extend rather than duplicate. Evaluate compatibility, maintenance, security, licensing, privacy, performance and tests; do not import untrusted code or disclose private source to public services. Record rationale and source references, preserve owner approval boundaries for installations and external disclosure, run targeted and full regression checks, commit actual source privately, and mark acceptance only on verified evidence. Latest is not automatically best; pin compatible versions and avoid gratuitous updates.

P03.2–P03.5 acceptance evidence: source 6325651f84472c21eb9cf410d62903bf46c92abc, CI 46681743727 (7/7); see [scoped acceptance](verification/p03-engine-acceptance.md). Historical pending notes above are superseded for these four steps.

### Mandatory external repository comparison for each work package
Owner directive: for each active implementation part, research other relevant public GitHub repositories before choosing an implementation. Search for the specific problem, compare multiple maintained upstream projects where available, inspect actual source, tests, license, recent releases/commits and security advisories, and document candidate URLs and pinned revisions plus selection/rejection rationale. Prefer the strongest fit for VisionScale's requirements, not popularity or recency alone. Reuse compatible licensed code with required notices only after review; otherwise implement the relevant design independently. Adapt and improve existing VisionScale modules rather than cloning entire projects. Preserve local-first execution, private repository confidentiality, owner-only access, approval gates and both-personality parity. Do not install or execute untrusted third-party code or transmit private project details; record when external search is unavailable or no suitable source exists. Verify targeted behavior, security, regression, compatibility and measurable performance where relevant before acceptance.

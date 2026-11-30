# Expandable AI capabilities

Status: requirements only. No new runtime implementation or tests claimed. Existing S03/S04 gates and common communication workflow remain binding.

## Capability categories
Knowledge (validated retrieval and memory); reasoning and mathematics (better model selection, calculators, solvers and evaluated models); languages and voice (local ASR/TTS and evaluated language support); programming (new languages, libraries, tools and test workflows); computer control (permissioned adapters); multimedia and documents (new model and processing integrations); automation (reusable workflows); specialized departments; resource efficiency (measured optimization). New categories may be proposed as needed. Capacity is constrained by hardware, software, data quality and permissions.

## Continuous improvement cycle
1. Evaluate actual tasks, errors, missing tools and measurable baseline.
2. Male/Female AI discuss need in one common conversation; submit preliminary research request with scope, reason, budget, risk and expected results.
3. Admin reviews, revises, approves or rejects research; no AI-initiated external research without scope approval.
4. Research and learn from vetted sources; compare licensing, dependencies, resource usage, security, benchmarks and alternatives. Treat external content as untrusted.
5. Submit report and immutable proposed changes, files, dependencies, capability metadata, tests, rollback, target and implementer to Admin.
6. Separate implementation approval; Female implements Male updates and vice versa; both may cooperate on shared components. No self-authorization.
7. Isolated testing, independent review, baseline comparison and backup. Explicit Admin activation; rollback failed or regressing changes.
8. Register accepted capability, make it available equally subject to shared policy, report in common conversation and monitor. Repeat only within authorized schedules/budgets.

## Registry contract
Proposed fields: stable capability ID, name, description, category, version, origin/evidence, model/tool adapter, dependency/license manifest, input/output contract, hardware/resource requirements, permissions, risk, test results, approval/package digest, activation state, superseded version and rollback reference. Enforce authorization at invocation, not merely in UI. Track candidate, research-approved, proposed, implementation-approved, staged, verified, active, suspended, revoked and retired states. Existing skill registry should be extended rather than duplicated where practical.

## Learning and model updates
Use validated knowledge, retrieval, skill installation and model routing first. Adding knowledge does not alter model weights. Model replacement or optional fine-tuning requires separate approved data/compute plan, privacy and license checks, benchmark, regression evaluation and rollback. No unlimited growth or guarantee of improved reasoning; resource constraints remain enforced.

## Acceptance gates
- [ ] Gap assessment with repeatable baseline tasks.
- [ ] Research and implementation authorization independently enforced.
- [ ] New capability registered, versioned, discoverable and usable by both personalities with equal policy.
- [ ] Unauthorized capability calls, privilege escalation and policy tampering blocked.
- [ ] Measured improvement and regression, resource and security tests recorded.
- [ ] Disable/revoke, rollback, restart and backup recovery verified.
- [ ] Real local model, browser and worker integration verified.

See COMMON_COMMUNICATION_WORKFLOW.md and PROJECT_COMPLETION_CHECKLIST.md.


## External agents, plugins and skills

Integrate the approved direction in [external agent, plugin and skill integration](AI_AGENTS_PLUGINS_SKILLS_RESEARCH.md). EXT01–EXT12 are pending cross-cutting work packages; preserve existing stage gates, local-first operation and Admin authority. Candidate selection does not authorize installation or external data disclosure.


## Teaching and education intelligence

[Teaching and education intelligence](TEACHING_EDUCATION_INTELLIGENCE.md) adds EDU01–EDU10 pending work packages for verified learning-to-teaching, age and knowledge level adaptation, universal simple explanations, curriculum, assessment and multilingual educational outputs. Both personalities share approved capabilities; owner-only access and existing approval and acceptance gates remain binding.

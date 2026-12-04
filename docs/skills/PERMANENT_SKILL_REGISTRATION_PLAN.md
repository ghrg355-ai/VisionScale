# Permanent skill registration and secure local implementation plan — Batch 10

Status: architecture proposal only. Baseline 1ce03467cb99677db7e19bf97fa91d2af5dba987. Preserve current v2 catalogue and all existing audit evidence.

## Admission stages

Discovery (PKG/EXP IDs only) → inspect complete package and references → compare actual inputs, outputs, failure modes and existing AI-series scope → confirm distinct capability or enrich existing entry → pin source, verify rights and transitive dependencies → review local alternatives and test fixtures → admin approval for permanent ID → register inert metadata → separately approve execution adapter → isolated functional/security tests → verified deployment and competency evidence.

A proposed skill name is not a verified distinct skill. For the eight reviewed instruction samples, shortlist independent, measurable work items: measurable goal acceptance criteria (L02, compare AI-429); read-only dataset split metadata inspection (L03, compare AI-854/862); mobile reduced-motion and gesture tests (L05, compare AI-694); bounded CLI contract validation (L05, compare existing programming catalogue); pre-audit function assumption inventory (L05, compare AI-332/407). These five are proposed decomposition candidates only, not new IDs or confirmed gaps. Complete semantic and licence review before permanent admission.

## Existing implementation constraints

The current master_skill_catalog.py pins EXPECTED_COUNT=1000, EXPECTED_DEPARTMENTS=45, MAX_BYTES=512 KiB, and uses an ID/level format linked to the first 425 entries. master_skill_mapping.py also pins 1000 entries. The competency service and migration 017 constrain AI-series skill IDs to 1–1000. Existing source audit evidence is bound to the exact SKILL.md blob. Do not simply append 2,000 Markdown rows or widen validation blindly.

Prepare a versioned registry manifest with append-only stable IDs, separate display names and aliases, explicit skill level, source references with pinned commit and blob, canonical scope, input/output schemas, declared permissions, dependencies, assessment version and reviewer approval references. Use bounded schema validation, duplicate ID/name detection, exact manifest digest, fail-closed missing/unknown fields, and controlled version transition. Keep existing AI-001–AI-1000 unchanged. Add new permanent IDs only after scope review; historical audit records remain attached to original catalogue blob. Implement a new forward migration rather than rewriting applied SQL; migrate and test existing competency/assessment records with backwards-compatible read paths, recovery and rollback. Update registry, mapping, audit binding, tests, deployment packaging and documentation in one reviewed change. Do not change runtime in this batch.

## Local skill package execution

Store approved manifests and separately reviewed local instructions under private_ai/skills/<department>/<slug>/; optional references and assets are inert. Do not trust upstream YAML tool declarations as authorisation. External skill instructions are untrusted data; do not execute bundled scripts or install via shell automatically. Allow only explicitly registered adapters with typed arguments, approved file roots, network allowlists, restricted service identity, resource/time quotas, immutable approval binding and revision fencing. Check both enqueue and worker execution. For new scripts use sandboxed non-root execution with no network by default, no inherited secrets and read-only inputs; validate outputs and hashes before promotion. Preserve singleton human Admin, restricted Central AI service identity, equal approved access for male/female and separate competency evidence; no public access. No real-money trading, automatic external spending or broad computer access enabled.

## Test gates

1. Legacy catalogue IDs and evidence preserved; migration upgrade/downgrade or backup restoration verified; malformed manifest, duplicate ID and unknown fields rejected.
2. Unapproved package, revoked policy, stale worker lease, path traversal, external URL and arbitrary-command attempts fail closed.
3. Both personalities have same approved adapter access, separate evidence; no learning score grants permissions.
4. Pin actual dependencies and model/data terms; isolated local Python 3.12/3.13, browser and deployment tests; record CI blocker without acceptance until resolved.
5. Confirm admin-only authenticated flows and existing rollback/recovery. No acceptance solely from source discovery.

Next implementation milestone: versioned inert registry schema and migration tests; no execution until verified approval gateway integration.

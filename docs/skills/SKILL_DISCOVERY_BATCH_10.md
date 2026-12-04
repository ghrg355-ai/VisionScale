# Skill discovery Batch 10

Baseline 1ce03467cb99677db7e19bf97fa91d2af5dba987; 2026-12-04.

| Repository | Pinned commit | Candidate paths |
| --- | --- | --- |
| openai/skills | 49f948faa9258a0c61caceaf225e179651397431 | 44 |
| huggingface/skills | b76dfd959d2b2efdd4ccd385df702a962b659cf2 | 19 |
| expo/skills | 1223b9b2e3e2081f6728369472601990515d9c58 | 25 |
| getsentry/skills | a582c51ee29d0f35e6ac321340796f77d43da733 | 31 |
| trailofbits/skills | 149d7b21f4067765b82e67029730b42d228ef4b4 | 97 |

218 raw paths; two test fixtures excluded, 216 added, 1,164 total across 13 repositories. New repository identities and trees checked; 5 URLs not in existing 379-source register. Keep original register and SA ledger byte-for-byte; supplemental source observations recorded in batch index. The 115/379 original counted evidence is unchanged; do not silently merge denominators.

## Selected instruction and licence review

| Skill | Level | Observed workflow | Dependency / restriction | Overlap decision |
| --- | --- | --- | --- | --- |
| [define-goal](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/define-goal/SKILL.md) | L02 | Measurable outcomes, explicit evidence, scope and stop conditions before execution. | No install dependency identified in inspected section; host goal-tool is not a VisionScale capability. | AI-429 goal decomposition is related but not equivalent; propose goal acceptance criteria as a narrower distinct candidate. |
| [cli-creator](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/cli-creator/SKILL.md) | L05 | Build reusable command line tools with stable JSON contracts and authentication. | Rust, Node or Python toolchain chosen according to workload; actual toolchain, package versions and credentials unverified. | Potential overlap with programming skills; reusable CLI contract validation warrants separate review. |
| [huggingface-datasets](https://github.com/huggingface/skills/blob/b76dfd959d2b2efdd4ccd385df702a962b659cf2/skills/huggingface-datasets/SKILL.md) | L03 | Read dataset subsets, splits, pages, filters, parquet links and statistics. | Network Dataset Viewer API; gated data needs authorised token. Later upload-related sections were not approved. | AI-854, AI-862, AI-982 overlap; propose dataset split metadata inspection, no upload. |
| [hf-cloud-python-env-setup](https://github.com/huggingface/skills/blob/b76dfd959d2b2efdd4ccd385df702a962b659cf2/skills/hf-cloud-python-env-setup/SKILL.md) | L04 | Isolate environment for cloud ML and check interpreter and SDK versions. | Upstream guidance favours 3.10–3.12, avoids 3.13+, uses boto3 and recommends latest packages. VisionScale requires reproducible pins and supports 3.12/3.13. No blind adoption. | AI-810 and AI-882 related; use only as research on isolated environment preflight. |
| [expo-animation](https://github.com/expo/skills/blob/1223b9b2e3e2081f6728369472601990515d9c58/plugins/expo/skills/expo-animation/SKILL.md) | L05 | Mobile UI motion, gestures, reduced-motion and real-device performance. | React Native/Expo, Reanimated, Gesture Handler, Expo Router and haptics; no native runtime tested. | AI-694 related; mobile reduced-motion and gesture handoff are distinct candidate tests. |
| [django-access-review](https://github.com/getsentry/skills/blob/a582c51ee29d0f35e6ac321340796f77d43da733/skills/django-access-review/SKILL.md) | L05 | Trace object authorization, ownership and tenant scope in authorised Django code. | Django/DRF code required; manifest refers to LICENSE, inspected header attributes OWASP CC BY-SA material; package licence scope unresolved. | AI-332/904/911 related; retain as defensive review method, not a new broad security skill. |
| [code-review](https://github.com/getsentry/skills/blob/a582c51ee29d0f35e6ac321340796f77d43da733/skills/code-review/SKILL.md) | L04 | Review regressions, performance, tests, architecture and security. | Requires scoped source access; no execution dependency established from inspected sections. | AI-809 and AI-332 overlap; prefer enrichment of existing review rather than new generic ID. |
| [audit-context-building](https://github.com/trailofbits/skills/blob/149d7b21f4067765b82e67029730b42d228ef4b4/plugins/audit-context-building/skills/audit-context-building/SKILL.md) | L05 | Map function assumptions, guarantees and dependencies before defensive audit. | Host workflow/subagent tools are not verified in VisionScale; root CC BY-SA obligations require review. | AI-332 and AI-407 related; candidate pre-audit assumption inventory, restricted to authorised repositories. |

| Repository | Licence path | Finding |
| --- | --- | --- |
| openai/skills | [skills/.curated/define-goal/LICENSE.txt](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/define-goal/LICENSE.txt) | Apache-2.0 |
| openai/skills | [skills/.curated/cli-creator/LICENSE.txt](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/cli-creator/LICENSE.txt) | Apache-2.0 |
| huggingface/skills | [LICENSE](https://github.com/huggingface/skills/blob/b76dfd959d2b2efdd4ccd385df702a962b659cf2/LICENSE) | Apache-2.0 |
| expo/skills | [plugins/expo/skills/expo-animation/LICENSE](https://github.com/expo/skills/blob/1223b9b2e3e2081f6728369472601990515d9c58/plugins/expo/skills/expo-animation/LICENSE) | MIT |
| expo/skills | [LICENSE](https://github.com/expo/skills/blob/1223b9b2e3e2081f6728369472601990515d9c58/LICENSE) | MIT |
| getsentry/skills | [LICENSE](https://github.com/getsentry/skills/blob/a582c51ee29d0f35e6ac321340796f77d43da733/LICENSE) | Apache-2.0 |
| trailofbits/skills | [LICENSE](https://github.com/trailofbits/skills/blob/149d7b21f4067765b82e67029730b42d228ef4b4/LICENSE) | CC-BY-SA-4.0 |

Seven licence texts checked at pinned commits. CC BY-SA requires applicable attribution/share-alike review, and OWASP-derived material in Django review has separate terms. Package scope, dependencies, redistribution, data/model licences and live compatibility not fully audited. No scripts or dependencies executed or installed.

## Full inventory lexical screening

All 948 prior and 216 new paths screened against all 1,000 existing AI names and 40 EXP names. 3 paths have exact normalized master-name matches; 650 have positive token-overlap shortlists (up to three); 33 repeated normalized package slug groups. No automatic merging. Lexical screening does not prove semantic overlap, and absent matches do not prove novelty. See [comparison JSON](SKILL_OVERLAP_SCREEN_BATCH_10.json).

Five proposed narrower capabilities and versioned registration, local sandbox, permissions and migration architecture recorded in [registration plan](PERMANENT_SKILL_REGISTRATION_PLAN.md). Actual implementation and formal acceptance remain pending. The master count stays 1,000/3,000. CS-01–04 discovery improved, CS-05/06 lexical screening complete for current inventory but semantic review pending; CS-07/08 partial; CS-09–11 design prepared, implementation pending; CS-12–16 pending. No CI or application testing performed.

[Batch 10 inventory](UPSTREAM_PACKAGE_INVENTORY_BATCH_10.json)

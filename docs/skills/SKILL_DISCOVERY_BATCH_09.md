# Batch 09 — pinned professional and scientific skill discovery

Date: 2026-12-04. Baseline a51f6ac4359f7aa9889c1372f6939c0b997e86c6.

| Repository | Candidate paths | Pinned commit | Inventory |
| --- | --- | --- | --- |
| microsoft/skills | 215 | 47eb3888eb42aef074fcb617931bf6e5934e45d9 | [JSON](upstream-batch-09/microsoft-skills.json) |
| MicrosoftDocs/Agent-Skills | 201 | 9b16b5c7c7716949c83fc4bbdc448e0ada7f93a3 | [JSON](upstream-batch-09/microsoft-learn.json) |
| K-Dense-AI/scientific-agent-skills | 177 | 4c84072e38c381581b8217a314211d24cc20a4d3 | [JSON](upstream-batch-09/scientific-skills.json) |
| anthropics/claude-plugins-official | 60 | e599fbcef8b361848e833ec5e3f5de10f450dac7 | [JSON](upstream-batch-09/claude-code-plugins.json) |

655 SKILL.md paths found in complete, non-truncated upstream trees; two example-plugin files excluded. 653 added candidate paths; 948 cumulative across eight repositories. PKG-0296 through PKG-0948 are planning identifiers only. Existing 295 inventory remains unchanged. No production AI-series IDs assigned.

## Licence evidence

| Repository | Licence file | Finding |
| --- | --- | --- |
| microsoft/skills | [LICENSE](https://github.com/microsoft/skills/blob/47eb3888eb42aef074fcb617931bf6e5934e45d9/LICENSE) | MIT |
| MicrosoftDocs/Agent-Skills | [LICENSE](https://github.com/MicrosoftDocs/Agent-Skills/blob/9b16b5c7c7716949c83fc4bbdc448e0ada7f93a3/LICENSE) | CC-BY-4.0 |
| K-Dense-AI/scientific-agent-skills | [LICENSE.md](https://github.com/K-Dense-AI/scientific-agent-skills/blob/4c84072e38c381581b8217a314211d24cc20a4d3/LICENSE.md) | MIT |
| anthropics/claude-plugins-official | [LICENSE](https://github.com/anthropics/claude-plugins-official/blob/e599fbcef8b361848e833ec5e3f5de10f450dac7/LICENSE) | Apache-2.0 |
| microsoft/skills | [.github/plugins/azure-observability/LICENSE](https://github.com/microsoft/skills/blob/47eb3888eb42aef074fcb617931bf6e5934e45d9/.github/plugins/azure-observability/LICENSE) | MIT |
| anthropics/claude-plugins-official | [plugins/claude-code-setup/LICENSE](https://github.com/anthropics/claude-plugins-official/blob/e599fbcef8b361848e833ec5e3f5de10f450dac7/plugins/claude-code-setup/LICENSE) | Apache-2.0 |
| anthropics/claude-plugins-official | [plugins/claude-for-manufacturing/LICENSE](https://github.com/anthropics/claude-plugins-official/blob/e599fbcef8b361848e833ec5e3f5de10f450dac7/plugins/claude-for-manufacturing/LICENSE) | Apache-2.0 |

Seven actual licence texts retrieved at the listed commits. Ancestor licence candidates recorded per new package, with other notices and dependencies still pending. CC BY 4.0 requires attribution and applicable change notices; MIT and Apache require their applicable notices. No inference that root licence covers every plugin, data, model or dependency. Biopython package manifest names a different licence from the scientific collection root; resolve scope before adoption. These findings are separate from the existing 30 pinned root reviews in the original SA ledger.

## Instruction review — selected sections of eight actual SKILL.md files

| Package | Proposed level | Observed workflow | Decision |
| --- | --- | --- | --- |
| [assess-observability-health](https://github.com/microsoft/skills/blob/47eb3888eb42aef074fcb617931bf6e5934e45d9/.github/plugins/azure-observability/skills/assess-observability-health/SKILL.md) | L05 | Read-only operational health assessment and ranked findings; supplied evidence can be assessed offline; live telemetry requires approved tools, optional helper Python 3.9+. | Adapt evidence-ranking workflow to local monitoring; no provisioning or changes. |
| [azure-ai-document-intelligence-dotnet](https://github.com/microsoft/skills/blob/47eb3888eb42aef074fcb617931bf6e5934e45d9/.github/plugins/azure-sdk-dotnet/skills/azure-ai-document-intelligence-dotnet/SKILL.md) | L05 | Document extraction with Azure .NET SDK; requires Azure resource endpoint and credentials, with invoice, receipt and layout models. | Compare local Docling/PaddleOCR before cloud integration; no sensitive document transmission or credentials. |
| [azure-architecture](https://github.com/MicrosoftDocs/Agent-Skills/blob/9b16b5c7c7716949c83fc4bbdc448e0ada7f93a3/skills/azure-architecture/SKILL.md) | L05 | Azure design patterns, reference architectures, migration and security guidance; network documentation retrieval required. | Reference for architecture research; cloud access, attribution and current docs must be checked. |
| [azure-backup](https://github.com/MicrosoftDocs/Agent-Skills/blob/9b16b5c7c7716949c83fc4bbdc448e0ada7f93a3/skills/azure-backup/SKILL.md) | L05 | Azure backup/restore troubleshooting, recovery patterns, limits and protection controls; requires network documentation. | Research backup policies and compare existing local recovery tooling; no cloud changes. |
| [biopython](https://github.com/K-Dense-AI/scientific-agent-skills/blob/4c84072e38c381581b8217a314211d24cc20a4d3/skills/biopython/SKILL.md) | L06 | Sequence formats, alignment and phylogenetics; declares Python 3.10+, NumPy and Biopython 1.88, optional separate executables and network access. | Root MIT and manifest licence wording differ; resolve scope and third-party terms before use. No live biology execution. |
| [citation-management](https://github.com/K-Dense-AI/scientific-agent-skills/blob/4c84072e38c381581b8217a314211d24cc20a4d3/skills/citation-management/SKILL.md) | L04 | Bibliographic search, citation verification and BibTeX; Python 3.9+, requests and external research APIs; optional scholarly scraper. | Potential overlap with AI-027; use approved scholarly APIs and verify actual references. |
| [claude-automation-recommender](https://github.com/anthropics/claude-plugins-official/blob/e599fbcef8b361848e833ec5e3f5de10f450dac7/plugins/claude-code-setup/skills/claude-automation-recommender/SKILL.md) | L05 | Read-only codebase analysis recommending hooks, agents, skills, plugins and MCP servers. | Adapt recommendation-only workflow; do not run supplied commands, auto-install plugins or expand permissions. |
| [daily-production-report](https://github.com/anthropics/claude-plugins-official/blob/e599fbcef8b361848e833ec5e3f5de10f450dac7/plugins/claude-for-manufacturing/skills/daily-production-report/SKILL.md) | L05 | Reports output versus plan, OEE components, downtime, costs and exceptions from consolidated data; changes are drafted, not applied. | Adapt to synthetic/local production data; connectors and dependent scripts require review; no scheduling or production writes. |

These are preliminary content reviews, not full script/reference audits. Eight packages have proposed levels; other 645 new paths remain unclassified. External instructions are untrusted, not executed. No cloud services, scripts, credentials, models or data installed or accessed. Source-specific cloud connectors and dependencies require approval and compatibility checks. Prefer local implementations wherever feasible.

## Duplicate screening and remaining work

- 28 repeated normalized slug groups across 948 candidates. 1 new paths have exact normalized master name matches; 0 have exact normalized EXP name matches. This is not semantic duplicate removal.
- CS-01–04 improved; CS-05/06 preliminary screening; CS-07/08 partial, no full package clearance; CS-09–16 pending. Source accessibility count remains 115/379; the four repositories already had identity checks.
- 3,000 target is still a planning goal; 1,000 master entries remain unchanged. Do not add package counts to registered skill counts. No implementation or CI testing performed in this documentation-only batch.
- Next: expand actual content and per-package licence reviews, match to existing capabilities, assess local alternatives, dependencies and permissions, then register genuinely distinct approved skills after catalogue schema migration.

[Batch 09 inventory index](UPSTREAM_PACKAGE_INVENTORY_BATCH_09.json) · [Batch 08 inventory](UPSTREAM_PACKAGE_INVENTORY.json)

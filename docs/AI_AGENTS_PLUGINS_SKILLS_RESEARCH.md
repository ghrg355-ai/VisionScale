# External agent, plugin and skill integration
Status: approved project direction; candidate evaluation and implementation pending. No external code installed. Preserve S02 acceptance and S03/S04 prerequisites.

## Two layers
Development-only: Claude Code, official Anthropic skills/plugins, Claude Code Action, Superpowers, Spec Kit, Everything Claude Code, SuperClaude, oh-my-claudecode, planning-with-files, compound-engineering-plugin, Trail of Bits skills. Evaluate overlapping frameworks individually. Claude hosted access requires separate authorized account, credentials and data disclosure; never assume offline Claude availability. Do not send private source or conversations to external providers by default.

Runtime candidates (evaluate, not automatic dependencies):
- https://github.com/NousResearch/hermes-agent — procedural learning and memory
- https://github.com/NousResearch/hermes-agent-self-evolution — evaluated improvement
- https://github.com/NousResearch/hermes-official-plugins — plugin patterns
- https://github.com/OpenHands/OpenHands — isolated coding
- https://github.com/langchain-ai/langgraph — durable orchestration
- https://github.com/crewAIInc/crewAI — delegation
- https://github.com/microsoft/autogen — collaboration
- https://github.com/FoundationAgents/MetaGPT — engineering roles
- https://github.com/agno-agi/agno — tool coordination
- https://github.com/run-llama/llama_index — retrieval
- https://github.com/infiniflow/ragflow — knowledge retrieval
- https://github.com/mem0ai/mem0 — memory
- https://github.com/modelcontextprotocol/servers — MCP patterns
- https://github.com/github/github-mcp-server — repository tools
- https://github.com/microsoft/playwright-mcp — browser testing
- https://github.com/upstash/context7 — documentation
- https://github.com/firecrawl/firecrawl — research
- https://github.com/vercel-labs/agent-browser — browser operation
- https://github.com/snyk/agent-scan — integration security
- https://github.com/punkpeye/awesome-mcp-servers — discovery only
- https://github.com/agentskills/agentskills — skill format
- https://github.com/blader/Claudeception — procedural learning
- https://github.com/thedotmack/claude-mem — development memory
- https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering — context
- https://github.com/Orchestra-Research/AI-Research-SKILLs — research
- https://github.com/addyosmani/agent-skills — engineering
- https://github.com/wshobson/agents — specialist roles
- https://github.com/nextlevelbuilder/ui-ux-pro-max-skill — UI
- https://github.com/vercel-labs/agent-skills — frontend
- https://github.com/vercel-labs/skills — skill discovery/installation

Development candidate URLs:
- https://github.com/anthropics/claude-code
- https://github.com/anthropics/skills
- https://github.com/anthropics/claude-plugins-official
- https://github.com/anthropics/claude-code-action
- https://github.com/obra/superpowers
- https://github.com/github/spec-kit
- https://github.com/affaan-m/everything-claude-code
- https://github.com/SuperClaude-Org/SuperClaude_Framework
- https://github.com/Yeachan-Heo/oh-my-claudecode
- https://github.com/OthmanAdi/planning-with-files
- https://github.com/EveryInc/compound-engineering-plugin
- https://github.com/trailofbits/skills

Repository names are shortlist references, not verified license or availability claims. Verify canonical repository, exact commit, license per component, dependencies, security advisories, provenance, telemetry, network requirements and resource cost before adoption. Prefer existing local implementations and small adapters; do not import redundant frameworks wholesale.

## Integration requirements
One human Admin and one delegated service identity; Male and Female have equal policy access. Specialist roles are bounded task roles, not new administrators or independent user-facing identities. All exchanged collaboration messages and approval records use common timeline. Private notes remain scoped. Research and implementation approvals separate; immutable package digest, explicit activation, independent tests and rollback. No automatic plugin execution, arbitrary shell, credential access, external data transfer or self-granted permissions. MCP servers and skill instructions are untrusted; validate tool schemas, outputs and permissions at execution, isolate subprocesses, deny network by default, cap time/resources, recheck revocation and record audit. Preserve licenses and attribution. Local-first operation after approved dependencies/models installed. No model-weight self-training claim.

## Specialist roles
AG01–AG20: architecture, planning, Python, frontend, database, AI/ML, cybersecurity, authentication, testing, debugging, performance, UI/UX, research, memory, voice, multimedia, documents, DevOps, license/dependency audit, independent review. Route through existing registry and shared authorization; no automatic privilege grants.

## Work packages
- [ ] EXT01 — Candidate inventory and verified upstream metadata (initial shortlist recorded).
- [ ] EXT02 — Pin versions, review licenses, security, dependency and compatibility.
- [ ] EXT03 — Claude development configuration and explicit provider authorization.
- [ ] EXT04 — Specialist role definitions and routing (S03/S05).
- [ ] EXT05 — Extend versioned skill registry (S09).
- [ ] EXT06 — Permissioned MCP adapter gateway (S08/S09).
- [ ] EXT07 — Hermes-style evidence-backed procedural learning (S04/S06/S09).
- [ ] EXT08 — Bounded multi-agent delegation and common timeline (S05).
- [ ] EXT09 — Controlled plugin staging, installation and permissions (S07/S08).
- [ ] EXT10 — Skill tests, baseline benchmarks and security regression (S09/S12).
- [ ] EXT11 — Admin approval, activation, revocation, backup and rollback (S07/S11).
- [ ] EXT12 — Real local integration, offline operation and acceptance (S10/S12).

These cross-cutting work packages extend S01–S12, not replace or mark them complete. Current S02 runtime blocker remains open.

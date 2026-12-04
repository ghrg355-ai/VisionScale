# VisionScale Pro — Private local Admin and AI

Development only; not yet a production-ready local installation. Use Python 3.12 or 3.13, install the requirements, initialize the sole Main Admin with `flask --app app bootstrap-admin`, and optionally configure `VISION_MODEL` for a locally installed Ollama model. Start the local model server separately and run `python app.py`. Prefer the localhost TLS deployment described in [deployment](docs/DEPLOYMENT.md); for trusted loopback HTTP testing only, set `VISION_LOCAL_HTTP=1`. Public access and registration are not part of the active scope. Legacy account records remain preserved but cannot authenticate. Local database contents are plaintext unless protected by the host. Use non-sensitive test data until security acceptance.

See [architecture](docs/ARCHITECTURE.md).

## Supported Python versions
Use Python 3.12 or 3.13. Python 3.10 is no longer supported. Docker uses Python 3.12.

## Master project requirements

See [VisionScale Pro — Master Project Requirements](docs/MASTER_PROJECT_REQUIREMENTS.md) for the complete target platform scope. This specification describes intended capabilities, not production readiness.

See [Project Completion Checklist](docs/PROJECT_COMPLETION_CHECKLIST.md) for numbered development progress and separate acceptance gates.

## AI skill and research source library

The [master skill catalogue](SKILL.md) contains 1,000 registered planning targets, not 1,000 accepted runtime capabilities. See the [unified skill and source index](docs/skills/UPLOADED_SKILL_INDEX.md) for the uploaded requirements, professional Agent Skills roadmap and combined candidate source register.

- [Uploaded requirements crosswalk](docs/skills/UPLOADED_SKILL_REQUIREMENTS.md): original 425 numbered skills and 1,497 extracted requirement rows, preserving development identifiers.
- [Additional skill research](docs/skills/UPLOADED_SKILL_RESEARCH.md): 40 proposed cross-field workflows and 54 named technology references.
- [Professional Agent Skills roadmap](docs/PROFESSIONAL_AGENT_SKILLS.md): beginner-to-expert curriculum and proposed expansion towards 3,000 skills.
- [Combined source register](docs/skills/UPLOADED_SOURCE_REGISTER.json): 379 distinct candidate URLs, including all 323 existing master-ledger URLs.
- [Existing verification ledger](docs/verification/master-skill-source-ledger.json): authoritative evidence for the original catalogue. The supplemental register is not an installation approval list.

Preserve existing skill IDs, audit history, equal approved capabilities for Male and Female AI, separate learning evidence and administrator approval controls. New source links require individual suitability, licence, dependency and security review before use. Public/user-facing functionality remains outside the active private deployment scope.

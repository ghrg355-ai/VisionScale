# VisionScale Pro — Private local Admin and AI

Development only; not yet a production-ready local installation. Use Python 3.12 or 3.13, install the requirements, initialize the sole Main Admin with `flask --app app bootstrap-admin`, and optionally configure `VISION_MODEL` for a locally installed Ollama model. Start the local model server separately and run `python app.py`. Prefer the localhost TLS deployment described in [deployment](docs/DEPLOYMENT.md); for trusted loopback HTTP testing only, set `VISION_LOCAL_HTTP=1`. Public access and registration are not part of the active scope. Legacy account records remain preserved but cannot authenticate. Local database contents are plaintext unless protected by the host. Use non-sensitive test data until security acceptance.

See [architecture](docs/ARCHITECTURE.md).

## Supported Python versions
Use Python 3.12 or 3.13. Python 3.10 is no longer supported. Docker uses Python 3.12.

## Master project requirements

See [VisionScale Pro — Master Project Requirements](docs/MASTER_PROJECT_REQUIREMENTS.md) for the complete target platform scope. This specification describes intended capabilities, not production readiness.

See [Project Completion Checklist](docs/PROJECT_COMPLETION_CHECKLIST.md) for numbered development progress and separate acceptance gates.

## AI skill and research source library

Open the [master skills and GitHub source file](SKILL.md). It is the single reference for the internal catalogue, discoverable upstream packages, uploaded requirements, professional skill families, and source and verification status. A listed skill or package is not necessarily implemented or approved for installation.

Older audit files and machine-readable inventories are preserved as supporting evidence. No existing skill IDs or approval controls are changed.

# VisionScale Pro — Admin & Private AI milestone 1

Local development only. Install Python 3.10+, run `pip install -r requirements.txt`, set `VISION_ADMIN_PASSWORD` to a strong unique password, and optionally set `VISION_MODEL` to an installed local Ollama model. Start Ollama separately, then run `python app.py`. Open http://127.0.0.1:5000 and authenticate as admin. Prompts are stored locally in SQLite in plaintext; use non-sensitive test data only. No autonomous execution, public deployment, or production authentication is implemented. Automation levels are a roadmap, not active capabilities.

See [architecture](docs/ARCHITECTURE.md).

## Supported Python versions
Use Python 3.12 or 3.13. Python 3.10 is no longer supported. Docker uses Python 3.12.

## Master project requirements

See [VisionScale Pro — Master Project Requirements](docs/MASTER_PROJECT_REQUIREMENTS.md) for the complete target platform scope. This specification describes intended capabilities, not production readiness.

See [Project Completion Checklist](docs/PROJECT_COMPLETION_CHECKLIST.md) for numbered development progress and separate acceptance gates.

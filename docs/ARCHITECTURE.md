# VisionScale architecture

Root app.py remains the Flask entry point. Domain implementations are in private_ai, automation, multimedia, security and backend/controllers. Root compatibility imports remain temporarily to preserve legacy cross-module imports. Frontend templates and static assets are separated under apps. Infrastructure and database scripts are separate. SQLite schema and VISION_DB remain unchanged. Legal files remain at root. Both extracted JavaScript files passed static syntax parsing. Python runtime, Docker and browser verification are pending. No public deployment.

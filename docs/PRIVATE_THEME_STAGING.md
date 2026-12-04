# Private staging for approved theme changes

This is a local operator tool, not a route for an AI or the web process to run arbitrary code. It supports only already-existing stylesheets under `apps/static/`, and only simple CSS custom properties with literal hex colours or small pixel values. The current approved development plan must target the private website or Admin dashboard and list the exact files. An older, revoked or expired approval does not work.

Prepare a JSON manifest. For each file supply its exact starting SHA-256 and the reviewed changes:

```json
{
  "files": [
    {
      "path": "apps/static/assistant/css/assistant.css",
      "base_sha256": "replace with the complete SHA-256 of the source stylesheet",
      "variables": {"--accent": "#226644", "--space": "12px"}
    }
  ]
}
```

Use only a trusted development computer and a staging output directory outside the repository.

```sh
python -m private_ai.personalities.upgrade_staging \
  --db ./vision.db --admin-id 1 --chat-id CHAT_ID --draft-id DRAFT_ID \
  --plan-id PLAN_ID --digest APPROVED_PLAN_DIGEST --source . \
  --output-parent /path/to/private/staging theme.json
```

The tool reads the database without writing to it. It creates a unique private bundle with a `before` copy, a `candidate` copy, and `report.json` containing the approval identity, assigned implementer, and file digests. The tool checks the rollback copy and original file, then rechecks the approval before saving the report. A failure removes the incomplete bundle.

The report is **not** a browser, accessibility, full application, or deployment approval. It does not prove an AI authored the candidate. An operator can inspect it and review it with the second AI. General code generation, automated peer review, and live activation are not connected.

# Part 20 — UI regression and CI diagnostic recheck

Baseline: ef9814bb28c8b6487b3b228ee4d954da65a94d35 (main, private repository).

## Verified local evidence

Reconstructed the two repository files in an isolated local directory and verified exact Git blob hashes before running tests:

- `apps/static/assistant/js/skill-management.js`: b3c6b06eb4d1b807f7d1bc905c75790ee40cf59f
- `tests/assistant_skill_management.cjs`: b3f9a8ff60daa860b38cc362e5cb631dfe0c6852

Node.js v22.16.0. `node --check apps/static/assistant/js/skill-management.js` and `node tests/assistant_skill_management.cjs` both succeeded (exit 0; `skill management controls passed`). The existing regression uses a simulated DOM and fetch, and verifies policy loading and revision binding, cancelled save, repeat-save rejection, changed identifier invalidation, installation and enable/disable request bodies, execution request and text output, failed inventory handling and missing-control tolerance. This is not a real-browser, authenticated server, or live-model test.

## CI recheck

Runner diagnostic run 46368843849, attempt 2: runner-smoke job 141698138020 and checkout-smoke job 141698140350 both failed with empty recorded step lists. The runner-smoke workflow requires only shell echo and python3 version, not repository checkout or application imports. Requested runner-smoke logs returned HTTP 404 BlobNotFound; the connector rejected the check-run annotation endpoint. The exact runner failure cause remains unknown. No further blind rerun was requested.

## Outstanding gates

Local environment has Node and pytest but lacks Flask, Werkzeug, Docker and Ollama. Playwright is installed but its Chromium, Firefox and WebKit executables are absent. Full authenticated HTTP, real browser, deployed container, live AI and final CI acceptance remain open. Owner-side next action: inspect the runner-smoke job annotation in GitHub and relevant Actions/billing settings, restore runner execution, and run the complete unchanged acceptance workflow. Part 20 stays at 8/10 checked source milestones; 20.5 and 20.10 remain open. No application source, security controls, acceptance assertions, production data, repository visibility or workflow requirements changed.

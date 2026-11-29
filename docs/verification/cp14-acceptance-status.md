# CP14 — Cross-platform acceptance status

Date: 2026-11-29

Reviewed revision: `8b6970b87219f225618a00fd7c34d265635d26e0`.

## CI evidence

Verification run `46281567418`: all seven jobs failed (Python 3.12, 3.13, live model, staging, Chromium, Firefox, WebKit).
Independent source run `46281567440`: job `141404714935` failed; step retrieval returned an empty list and log retrieval returned HTTP 404 BlobNotFound. Root cause is undetermined.

## Independent browser attempt

The PWA worker and registration script were retrieved and reproduced locally; Git blob hashes matched `2197ff1b4f943366d9591bdd54c64acd700030e1` and `47837acfcf95c32e8129505c96e997aa9041cabe` respectively. Chromium 144.0.7559.96 launched using Playwright, but navigation to the isolated loopback HTTP fixture failed with `net::ERR_BLOCKED_BY_ADMINISTRATOR`. No browser assertions ran. The environment policy was not bypassed. This is an execution-environment limitation, not evidence of a VisionScale browser defect.

## Decision

Acceptance withheld. Do not claim production readiness, cross-browser certification, or physical-device verification. Earlier standalone regression evidence is limited to its stated scope. No test assertions were removed or weakened. Resume CP14 once an authorized browser test environment and usable CI diagnostics are available. Independent research development may proceed separately without treating this gate as passed.

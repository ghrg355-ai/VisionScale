# Part 21 — Development and acceptance status

Part 20.5 and 20.10 remain pending. Classical processing source is not an acceptance waiver.

- [x] 21.1 Initial processing contract and architecture — 10 contract tests passed.
- [ ] 21.2 Classical image resize, enhancement and restoration source tested; AI super-resolution pending.
- [ ] 21.3 Compression and measurement — bounded image target-size search, encoding MAE and byte measurement tested; video target-size search and advanced perceptual metrics pending.
- [ ] 21.4 Autocontrast and explicit-colour transparency tested; segmentation, colour profiles and authorized editing pending.
- [ ] 21.5 Classical video resizing, restoration, encoding and conversion tested with synthetic silent MP4; additional fixtures and AI engine pending.
- [ ] 21.6 Image EXIF/ICC presence and metadata stripping tested; controlled PNG text replacement tested (11/11 separate local tests); broader metadata editing and video inspection pending.
- [ ] 21.7 Owner-scoped SQLite state and cancellation capacity retention tested; atomic owner-scoped result storage tested; source authorization, worker authentication and isolated execution (output verification primitive tested locally), migration, retention, physical cancellation and recovery pending.
- [ ] 21.8 Public/User/Admin UI and API integration pending.
- [ ] 21.9 Selected security regression and real generated fixtures passed locally; full application, browser, Docker and deployment verification pending.
- [ ] 21.10 Final acceptance pending.

Actual isolated combined run /tmp/vs21: 55 passed in 3.53s (10 contract, 15 image, 12 video, 8 job state, 10 image budget). Initial contract test blob f3919723c78dc2235d844408958828e5f48b107e; budget source 230b322868c60206753cf1ac33700cc84c74c957; tests 3b576982f84df7cf4cc78b14398b4be428603042. Initial contract check only, not full architecture acceptance. Finite quality search tries at most seven encodes and preserves dimensions; rejects unattainable size rather than promise lossless compression. Requires trusted isolated worker. No public execution route, production database change or deployment.

Evidence: [image](part-21-image-engine.md), [video](part-21-video-engine.md), [job state](part-21-job-state.md). Existing CI blocker remains; do not mark Part 21 complete.

[PNG text metadata verification](part-21-png-metadata.md) — 11/11 separate local tests; not a combined rerun.

[Cancellation capacity verification](part-21-cancellation-capacity.md) — 4 new job tests passed alongside 11 PNG metadata tests. Full suite not rerun.

[Atomic result publication](part-21-result-publication.md) — 10/10 separate local tests passed; prior suites not rerun.

[Output verification primitive](part-21-output-verification.md) — 25/25 combined local tests (10 storage + 15 verifier). Actual isolated deployment and publication wiring remain pending.

[Admin attachment source binding](part-21-attachment-binding.md) — 40/40 selected local tests (25 previous plus 15 new); private service only. Remaining public/user source authorization, worker deployment, production schema, routes and runtime acceptance are pending. Part 20.5 and 20.10 remain pending.

[Image worker process protocol](part-21-image-worker.md) — 49/49 selected local tests (40 existing + 9 new). Container isolation and host publication wiring pending.

[Private image dispatcher](part-21-image-dispatch.md) — 54/54 selected local tests (5 new). Real subprocess round trip with mocked Docker/cleanup; deployed isolation and recovery remain open.

[Processing supervisor and container packaging](part-21-processing-supervisor.md) — 60/60 selected local tests (6 new); Docker smoke script syntax checked, actual container build/recovery pending.

# Part 21 — Advanced image and video processing

Part 20.5 and 20.10 remain pending. Development proceeds in parallel by explicit user instruction; no acceptance waiver.

Existing source audit: multimedia production manifests are descriptive and disable execution; public media preview has isolated image/video validation, storage and delivery components. Reuse these boundaries rather than exposing arbitrary commands or treating manifests as authorization.

- [ ] 21.1 Processing contract and architecture — initial source and tests added; execution unverified.
- [ ] 21.2 Image resize, enhancement, restoration and upscale.
- [ ] 21.3 Compression and quality measurement.
- [ ] 21.4 Colour, background and authorized editing.
- [ ] 21.5 Video processing and conversion.
- [ ] 21.6 Metadata inspection and editing.
- [ ] 21.7 Owner-scoped jobs, quotas, cancellation and isolated execution.
- [ ] 21.8 Public/user/admin integration and responsive interface.
- [ ] 21.9 Security, real fixtures and deployment verification.
- [ ] 21.10 Final acceptance.

Initial contract is deliberately validation-only, with fixed output dimensions and format allowlists. It does not perform transformations, grant authorization, accept paths or shell commands. Future operation-specific schemas and engine availability checks required. No promise of lossless arbitrary compression. Tests authored but not executed in this turn. Existing CI blocker remains.

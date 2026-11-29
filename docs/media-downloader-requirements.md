# Media downloader and enhancement module

Integrate into existing VisionScale public and registered-user UI, shared backend and admin controls. Preserve existing architecture and features.

## Requirements
- Accept single or multiple authorized image/video URLs and local uploads.
- Use permitted source adapters; YouTube downloads only where authorized by the platform. Do not bypass access controls or DRM.
- Independent jobs, preview, progress, cancellation and individual file download. One selected file is delivered directly; multiple selected files may be delivered together as a ZIP. Individual downloads remain available. Enforce ownership, expiry, safe archive names and aggregate size limits.
- Image/video upscale and enhancement with supported format and resolution selection. Report actual processing capability; do not claim unsupported AI models.
- Reuse existing membership, authorization, storage, retention and processing policies. Public limits and registered-user entitlements controlled by admin.
- Validate URLs and redirects, prevent SSRF and private-network access, bound resource use, validate media types, isolate processing, enforce ownership and expiration on download.

## Implementation sequence
1. Inspect existing architecture and roadmap; assign module number without conflicting with existing work.
2. Add source adapter and job contracts, permission checks and tests.
3. Implement permitted media fetching and individual file delivery.
4. Integrate public/user UI and existing upscale/enhancement pipeline.
5. Add admin controls, integration tests and CI acceptance.

Status: approved requirements only; implementation and CI acceptance pending.

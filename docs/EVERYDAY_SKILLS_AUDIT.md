# Everyday skills: audit and integration

Audit of private main at `2b263c0c4944fd3b79333f8878fc3832cd55f48e`: **152 Markdown files read**. The counts below describe product capabilities, not the target catalogue count. Dependencies and evidence in historical research notes are not proof of current runtime support.

## Connected to private chat

Select a personality and an **Everyday skill** in the single chat page. These eleven choices use the existing local model and Communication department. They are advisory text only: selecting a skill does not use a tool, start network research, alter a file, create a media file, or grant approval. Both personalities have equal access under ordinary admin and model settings.

| Skill | Typical task |
| --- | --- |
| Study coach | A beginner explanation, example, and short quiz |
| Everyday tech help | Safe, reversible troubleshooting on an owned device |
| Teaching script writer | A learner-specific lesson with narration, visual cues, and assessment |
| Narrated video planner | Timed shots, framing and motion, transitions, optional narration and audio cues, and an asset review checklist; no actual rendering |
| Office and spreadsheet helper | Explain document formatting or an Excel formula with an example |
| Everyday writing | Draft a message, letter, summary, or checklist; no sending |
| Research evidence review | Compare an editable draft of saved cited excerpts; do not browse or promote claims |
| Research idea brainstormer | Compare testable AI/software ideas, baselines, and small experiments; no browsing or experiments run. See [source notes](../SKILL.md#orchestra-research-source-notes) |
| Research planner | Prepare a public question and a source/evidence plan; no browsing |
| Release evidence review | Match completion claims to supplied test evidence; distinguish verified scope from failures and gaps |
| Feature acceptance planner | Before development, draft checks that could disprove the expected behavior without executing them |

The feature acceptance planner adapts the method in [100x Engineer's Prove It](https://github.com/DeadInternetStudios/100x-engineer-skill/blob/b147169877c1f0036d773163e085feeeb9616174/standalone/prove-it/SKILL.md) as original VisionScale advice. It complements release evidence review: one defines checks before development, the other evaluates results afterward. VisionScale does not install the CLI, run background jobs or subagents, change model access, or provide formal verification through this skill.

The video planner uses original VisionScale guidance inspired by [Video Shotcraft's shot planning and audio workflow](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/SKILL.md). It works from the admin's brief and supplied timing; it does not capture pages, align to measured music, fetch assets, or render. The upstream [music notes](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/assets/audio/ATTRIBUTION.md) and [sound-effect notes](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/template/public/audio/ATTRIBUTION.md) distinguish media licensing from the code license. No upstream assets, scripts, templates, or Remotion dependencies were imported.

The release review uses original VisionScale guidance based on the general approach in [Coco's verification skill](https://github.com/coco-research/coco/blob/0a2f5230582fdbc47440549747f737cc55f253aa/skills/verification-before-completion/SKILL.md). The [upstream notice](https://github.com/coco-research/coco/blob/0a2f5230582fdbc47440549747f737cc55f253aa/NOTICE) describes mixed component licensing. VisionScale did not copy upstream files or install commands, hooks, subagents, or packages. [Code verification](https://github.com/coco-research/coco/blob/0a2f5230582fdbc47440549747f737cc55f253aa/skills/code-verification/SKILL.md) and [document sync](https://github.com/coco-research/coco/blob/0a2f5230582fdbc47440549747f737cc55f253aa/skills/doc-sync/SKILL.md) remain references, not integrations.

## Existing routes and remaining work

- **Internet research:** use the existing Research controls or research-only approval on an update draft; both are separate from advisory planning. Finished reports now include a read-only evidence comparison: exact cited excerpts, matching wording, possible number differences and unreviewed support or contradiction proposals. These signals do not establish agreement or publish knowledge. Verify the real provider on a local installation.
- **Documents and photos:** attachment and export workflows have scoped verification; full OCR and visual interpretation are different features. Inspect their own evidence before claiming support.
- **Voice:** on-device dictation and local playback are initial browser features, not audio rendering.
- **Narrated video rendering:** [local renderer](NARRATED_VIDEO.md) combines timed stills, narration, and optional music into MP4. Admin-chat job and private-download integration, generated artwork, advanced multilingual voices, and voice cloning remain separate.
- **Next everyday candidates:** translation and language practice, document summarization, accessibility checks, spreadsheet imports and charts, and guided basic computer maintenance. Prefer existing private APIs and separately approve any new dependency, network tool or destructive operation.

Requirements used: [master scope](MASTER_PROJECT_REQUIREMENTS.md), [teaching](TEACHING_EDUCATION_INTELLIGENCE.md), [voice](ADVANCED_ASSISTANT_VOICE.md), [professional skill roadmap](PROFESSIONAL_AGENT_SKILLS.md), [scope and verification checklist](PROJECT_COMPLETION_CHECKLIST.md), and [root catalogue](../SKILL.md).

## Learn a reusable workflow from completed chat work

From a completed reply, choose **Prepare reusable skill**. Review the proposed text, remove one-off or private details, and record what worked. The draft itself grants no capability. The signed-in Admin reviews and approves the exact steps separately. Both AIs can then select them in Everyday skill as advisory text only. Revocation stops outstanding jobs using those steps and removes the skill from selection without deleting conversations. This is reusable guidance, not model retraining or an external skill installation.

## Teach from a reviewed attachment

Scan and inspect an attachment, choose a personality, then choose **Teach from this file**. Choose English, Bengali, or Hindi and the learner level. The signed-in Admin grants one lesson from the currently reviewed extracted text. VisionScale uses the existing local model and validates the cited excerpt identifiers before saving the response. Character offsets identify text from the named file, not page numbers. OCR and spreadsheet reading depend on existing extractor support; this change adds no external service. A changed review, model, or authorization invalidates the lesson, and the original file is not modified.

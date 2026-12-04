# VisionScale Pro — Common three-participant communication and approval workflow

Status: the per-conversation Admin switch and one-hop text peer reviews are implemented. Autonomous multi-turn discussions, voice, and full live-model acceptance remain pending. Applies to the existing private Admin/AI system. Preserve S03/S04 verification gates and existing message history.

## 1. Identity and visibility
Exactly one human Main Admin and one Central Private AI service identity containing two equal personalities. The common conversation is shared by Admin, Male AI and Female AI. Admin sends to either named AI. An AI may send to the other AI only while Admin has enabled AI-to-AI communication. Peer-to-peer exchanged messages are persisted in the same conversation, not a hidden chat, separate workspace or combined recipient mode. AI access to each conversation transcript is filtered by the Admin setting below; private notes and internal model computation are not exposed as messages. The shared transcript records actual exchanged messages, findings and concise decision rationales, not hidden chain of thought. The human Admin remains the sole approval authority. No additional human or service administrator identities.

### Admin toggle: AI-to-AI communication

The switch lives on the existing chat page and is saved separately for each conversation. While On, the Admin can choose **Ask other AI to review** on a completed direct reply. The other AI replies in the same timeline with visible sender and recipient. Each source reply can queue one peer review; no recursive or automatic follow-up runs. Recent text and relevant earlier saved excerpts are provided within a bounded model input; other chats and private notes are not shared. The Admin can still read the saved transcript through the chat history. Switching modes cancels work still using the prior mode and does not alter saved text.

- **Off (default):** Male AI only receives its exchanges with Admin; Female AI only receives its exchanges with Admin. Neither AI can send to the other, route a task to it, or retrieve the other's Admin exchanges or past AI-to-AI messages as model context. Unattributed legacy exchanges cannot be assigned to a personality by guessing. Admin can still message either AI and review the full retained timeline.
- **On:** Either AI may send to the other in the same timeline, within existing approval, permission, and collaboration limits. Admin can involve either AI in turn or both in a three-participant discussion. In a three-participant discussion, all three may see the complete saved text history of that conversation, including earlier turns with only one AI. Separate chats and private notes are not included. This does not expose the other AI's private notes or change research, tool, installation, or activation permissions.
- Only the signed-in Main Admin may change the persistent setting. Enforce it on the server, not just in the interface. Switching off invalidates pending or in-progress peer work and any generation already using context now excluded. Do not replay cancelled work when switching back on. Preserve saved history and show Admin the effective setting.
- Verify Off and On for both directions, exact history visibility per personality, private-note isolation, non-admin denial, reload/restart, queued and running work, and preservation of Admin history. The two independent Admin-to-AI chat paths must work in both modes.

## 2. AI-originated requirements
1. Either AI identifies a need.
2. Male and Female AI discuss the need within the common timeline, compare possible approaches and summarize the requirement. This preliminary discussion does not authorize internet research, protected tool calls or changes.
3. Submit a preliminary requirement card to Admin: problem, requester, participants, reason, proposed research scope, expected sources/tools, budget, risk, expected deliverables.
4. Admin reviews, approves, revises or rejects the scoped research request. No AI-originated external research starts before approval.
5. Both AIs conduct authorized research, divide tasks, evaluate sources, review each other's findings and record progress and exchanged messages.
6. Publish the research report and final implementation proposal with evidence, exact file manifest, proposed changes, dependencies/licenses, risks, permissions, tests, expected result, backup and rollback.
7. Admin separately reviews and approves or rejects the immutable implementation package.
8. Execute only the approved scope. Female implements approved Male updates and Male implements approved Female updates; both cooperate on Admin/shared-system tasks.
9. Isolated testing, independent verification, backup, explicit activation and rollback remain mandatory. Save results in common chat. Research approval is not implementation or production activation approval.

### Admin-controlled updates proposed by both AIs

A discussion or peer review can produce a draft, never permission to research, write, install, or activate an update. A proposal identifies what would change, whom it affects, why it is useful, the alternative of making no change, and the risks.

1. **Set the boundaries.** Admin may reject the draft, request revisions, approve a limited investigation, or use existing restrictions without adding new ones. Admin may set permitted tools and data, affected components, prohibited actions, time and cost limits, and required tests. Existing permissions, approvals, and safety limits always remain in force.
2. **Return for review.** After an authorized investigation, the AIs return to the same conversation with the findings and an exact versioned development plan: requested changes, affected files or components, evidence, acceptance tests, risks, and rollback. Admin can ask them to revise it again, reject it, or explicitly approve that exact plan. Research approval, a chat message, or one AI agreeing with the other does not grant development approval.
3. **Develop only after approval.** Allow only the approved work in an isolated test environment. Material changes to the proposed work or its limits invalidate that approval and go back to Admin. Admin can pause or revoke approval. Present tests, changes and rollback steps in the same chat; deployment, activation, permission changes and model replacement are not implied by permission to develop.

**Who prepares and who applies the update.** Male AI prepares the proposed package for changes to its own profile; after Admin approves the exact package, Female AI is the designated implementer. Female AI prepares its own proposed changes and hands the approved package to Male AI. Neither personality can approve, apply, or activate a package to itself or change its authorized scope. When Admin asks for changes to the private website or Admin dashboard, both AIs may collaborate on the same approved package, with a designated implementation and independent review role.

**Preserve existing data and show what changed.** Before a change can be activated, create a recoverable backup and test the update, migrations and rollback on a private copy. Verify prior conversations, notes, account data and settings remain available and unchanged except for changes explicitly approved by Admin. Do not delete or overwrite unrelated records. Present the approved scope, package version, actual files changed, tests, data-preservation evidence and rollback steps in the shared conversation. Admin can accept, reject or request changes; live activation requires separate approval of the tested package. After an approved activation, report what actually changed and whether the post-update data checks passed.

Wire this into the existing S06–S08 proposal, approval, and staging controls rather than inventing a second approval channel. As the first chat integration, Admin can save an immutable update draft from a completed peer review in the same conversation. It records the conversation excerpts, target, proposer, reviewer, proposed implementer and Admin limits. Saving or revising a draft grants no permission and starts no research, coding or activation. The exact research/development approval and staged execution handoff still needs integration.

## 3. Admin-originated requirements
Admin states a task in the common timeline and addresses either AI. That AI may involve its peer. An explicit Admin instruction to research authorizes only the stated research scope, subject to capability policies; if scope is unclear or a new protected tool, external access or permission is needed, ask for scoped approval first. The two AIs discuss, research, compare evidence and prepare a joint report. The Admin reviews the report and separately approves any proposed implementation after research. Pure information requests can be answered without inventing an implementation step. Any action outside the approved scope requires fresh permission. Admin can pause, cancel, revise, reject or revoke at any point.

## 4. Common timeline UI and data contract
Use one chat page with a ChatGPT-style list of separate conversations and a New Chat action. Each conversation has its own transcript; switching profiles or inviting both does not start a separate chat. Extend the existing common conversation and queue, never create a parallel chat interface. Persist a unique message ID, conversation ID, sender (admin/male/female), recipient (admin/male/female), event type, UTC timestamp, ordering sequence, reply/task/requirement linkage, content or artifact reference, provenance and retention metadata. Render sender and recipient labels, AI-to-AI discussions, requirement cards, research scope approval cards, progress, evidence/report cards, implementation approval cards, test and result cards in chronological order. Approvals link to immutable versioned scopes and digests, and are recorded as actual decisions, not inferred from AI text. Support existing history/search, responsive text/voice, replay/reconnection, cancellation and attachments. Preserve old exchanges without invented attribution. Store chat text locally until Admin explicitly deletes it; there is no automatic expiry or deletion of chat text. Ending a session, reopening a chat, changing the participants, or switching collaboration off must not delete any text. Keep independent retention for analyses and exports unchanged. Private source data and conversations do not go to GitHub.


This supersedes automatic expiry for saved conversation text only. Conversation text is distinct from model input limits and memory settings.

## 5. Authorization and lifecycle
Preliminary discussion -> requirement submitted -> awaiting research approval -> research approved -> researching -> research complete -> awaiting implementation approval -> implementation approved -> staging/execution -> verification -> activation authorization where applicable -> complete or rollback. Rejection, cancellation, expiry, failure and revocation are explicit states. Only authenticated Admin can approve; use durable scopes, digest binding, permission revision checks at claim/checkpoint/publication, expiration and audit. Changes to scope or package require fresh approval. No research token can grant write/installation or production deployment. Model outputs are untrusted proposals, not credentials. Respect existing security gateway.

## 6. Collaboration safeguards
Bound turns, time, tokens, concurrency and tool/network budget per task. Stop on completion, disagreement requiring Admin, budget exhaustion, cancellation, permission change or failure. Avoid recursive message loops and duplicate messages; use idempotency keys and atomic state transitions. Recover interrupted work without automatically repeating uncertain side effects. Equal permission policy for both personalities; authenticated internal service actions and human oversight mandatory. Do not fabricate research, results or approval.

## 7. Acceptance gates
- [ ] Admin-to-AI, AI-to-Admin and both directions of AI-to-AI messaging persisted and visible after reload/restart in same conversation.
- [ ] Correct sender/recipient attribution, chronological ordering, task linkage, history search, Admin-only manual chat deletion and legacy preservation.
- [ ] No private-note leakage through peer collaboration; no extra Admin accounts or hidden workspace.
- [ ] AI-originated research blocked before approval; approval bound to scope; rejection, expiry and revocation tested.
- [ ] Admin-originated research stays within explicit scope; additional permissions require review.
- [ ] Research report and final proposal saved; implementation blocked until separate Admin approval.
- [ ] Mutual implementation direction, immutable package binding, no privilege expansion, independent testing and activation/rollback tested.
- [ ] Loop limits, cancellation, restart recovery, idempotency and worker authorization tested.
- [ ] Real authenticated HTTP, browser/device, live local AI and offline/controlled network tests passed.

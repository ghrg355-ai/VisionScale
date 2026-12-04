# Advanced assistant and voice specification
Status: the shared chat has original profile avatars and an initial browser-local voice interface. S03/S04 acceptance, physical microphone/playback checks, and the full S05 voice engine remain open.

## Interface
One common conversation timeline, recipient selector Male/Female, text and microphone composer, optional expandable voice console with waveform and explicit listening/thinking/speaking/interrupted/error states. Transcript and reply belong to the same message/job. All exchanged Male/Female AI collaboration messages and Admin messages are saved in the common three-participant timeline. Research requests, findings, approval decisions and outcomes appear there too. See [common communication workflow](COMMON_COMMUNICATION_WORKFLOW.md). Controls: start, stop, mute, interrupt, playback, language, voice and speed. Keyboard and screen-reader support, reduced motion, responsive layout, light/dark. Task and approval cards show exact action and status. Never simulate a successful action.

## Initial on-device voice controls

Select either avatar to address that AI in the single chat. The Voice panel stays off until called. On a supported secure browser with an installed speech pack, **Start microphone** dictates one short editable draft; it never sends the message. **Listen locally** reads the first 1,600 characters of an AI reply using a device voice for the selected language. There is no remote voice fallback, no automatic voice-pack installation, and no audio-upload endpoint. English, Bengali, and Hindi options depend on device packages; the text composer is always available. Stop cancels listening or playback, and voice stops on navigation or when the tab becomes hidden. The microphone policy remains restricted to the authenticated chat page.

Physical speech quality, distinct profile voices, streaming audio, wake words and hands-free conversation are not part of this initial implementation.

## Optional camera photo attachment

Only the authenticated chat page can request camera permission. Select a conversation, open **Camera**, and explicitly press **Start camera**. Front/rear is a preference; use an existing photo attachment if camera access is unavailable or denied. The preview has no microphone track and is never streamed or recorded. Taking a JPEG stops the camera; only **Attach photo** sends the still image to the local app’s existing attachment and quarantine path. It does not send the photo to a model or authorize image analysis. Closing the panel, changing conversations, hiding the tab or the preview timeout releases live tracks and discards an unsaved capture.

Chromium and WebKit were tested with a simulated camera at a narrow viewport. Physical camera and device-specific permissions still require verification.

## Local architecture
Microphone capture (browser permission and secure context) -> bounded audio transport -> voice activity detection -> local ASR -> editable transcript -> existing authenticated conversation queue with immutable recipient -> local model -> sentence-buffered TTS -> cancellable audio playback. Interruption cancels playback and requests generation cancellation; late chunks fenced by session/job identity. No independent chat endpoint or bypass of approvals.
Candidate technologies, not selected dependencies: Web Audio/AudioWorklet, WebRTC audio processing, faster-whisper/whisper.cpp, Silero VAD, local multilingual TTS such as Piper or other licensed models after Bengali/Hindi/English quality evaluation. Compare CPU/GPU resource use and offline model availability. No external provider required.

## Emotional expression for both personalities (S05)
Give Male AI and Female AI distinct, recognizable expressive profiles in both text and local speech. Each profile must support the same range: neutral, warm, excited, empathetic, reassuring and serious. Distinguish the profiles through phrasing, pacing, emphasis and voice delivery, not assumptions about which emotions either gender can express. Treat these as communication styles, not evidence that the AI feels emotions.

Use the conversation and the Admin’s explicit preferences to choose an appropriate tone. Default to calm, clear delivery when uncertain. Allow the Admin to select a tone, adjust expressiveness or return either personality to neutral. Emotion style must not alter facts, permissions, tool access or approval rules.

Acceptance: verify that both personalities can express the same tones distinctly and respectfully in Bengali, English and Hindi, that text and audio match, and that neutral overrides and recipient changes take effect correctly. No implementation or acceptance is claimed here.

## Skills
VRINDA-inspired multilingual conversation and memory; JARVIS-inspired approved application launch, file operations, system health, automation and scheduling; Claude-inspired reasoning, code review, document analysis, research and test-driven development. Reuse existing departments and tool registry. Both personalities use the same policy. Tool requests are structured proposals; risky operations require exact human approval and sandboxed execution. No arbitrary shell access. Review external licenses before reuse.

## Privacy and acceptance
Microphone off by default. Continuous mode and wake words opt-in, visible active indicator, immediate stop. Raw audio ephemeral by default; transcript follows common chat retention. No voice biometrics as sole authentication. No hidden cloud fallback. Measure end-of-speech to first audible response, transcription accuracy per language, interruption latency, audio quality, CPU/RAM/VRAM and offline behavior on actual target hardware. Provisional targets: first audio within 2 seconds on suitable hardware for simple requests, playback interruption within 250 ms; targets not guarantees. Test cross-personality recipient binding, permission revocation, disconnect/reconnect, stale audio rejection, accessibility and real desktop/mobile browsers. S05 begins after S03/S04 gates; all S05 items pending.

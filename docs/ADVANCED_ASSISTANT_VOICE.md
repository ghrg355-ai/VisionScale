# Advanced assistant and voice specification
Status: requirements only; S03/S04 acceptance remains open. No voice engine or external integration is claimed implemented by this document.

## Interface
One common conversation timeline, recipient selector Male/Female, text and microphone composer, optional expandable voice console with waveform and explicit listening/thinking/speaking/interrupted/error states. Transcript and reply belong to the same message/job. Controls: start, stop, mute, interrupt, playback, language, voice and speed. Keyboard and screen-reader support, reduced motion, responsive layout, light/dark. Task and approval cards show exact action and status. Never simulate a successful action.

## Local architecture
Microphone capture (browser permission and secure context) -> bounded audio transport -> voice activity detection -> local ASR -> editable transcript -> existing authenticated conversation queue with immutable recipient -> local model -> sentence-buffered TTS -> cancellable audio playback. Interruption cancels playback and requests generation cancellation; late chunks fenced by session/job identity. No independent chat endpoint or bypass of approvals.
Candidate technologies, not selected dependencies: Web Audio/AudioWorklet, WebRTC audio processing, faster-whisper/whisper.cpp, Silero VAD, local multilingual TTS such as Piper or other licensed models after Bengali/Hindi/English quality evaluation. Compare CPU/GPU resource use and offline model availability. No external provider required.

## Skills
VRINDA-inspired multilingual conversation and memory; JARVIS-inspired approved application launch, file operations, system health, automation and scheduling; Claude-inspired reasoning, code review, document analysis, research and test-driven development. Reuse existing departments and tool registry. Both personalities use the same policy. Tool requests are structured proposals; risky operations require exact human approval and sandboxed execution. No arbitrary shell access. Review external licenses before reuse.

## Privacy and acceptance
Microphone off by default. Continuous mode and wake words opt-in, visible active indicator, immediate stop. Raw audio ephemeral by default; transcript follows common chat retention. No voice biometrics as sole authentication. No hidden cloud fallback. Measure end-of-speech to first audible response, transcription accuracy per language, interruption latency, audio quality, CPU/RAM/VRAM and offline behavior on actual target hardware. Provisional targets: first audio within 2 seconds on suitable hardware for simple requests, playback interruption within 250 ms; targets not guarantees. Test cross-personality recipient binding, permission revocation, disconnect/reconnect, stale audio rejection, accessibility and real desktop/mobile browsers. S05 begins after S03/S04 gates; all S05 items pending.

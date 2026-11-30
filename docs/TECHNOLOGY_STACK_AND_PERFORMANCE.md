# VisionScale Pro — Technology stack and performance architecture

Status: proposed technical architecture, not installed dependencies or verified benchmarks. Local-first private deployment; one Admin, two equal AI personalities, one common communication system. Preserve existing Flask, SQLite, queue, SSE, authentication and approval architecture. Adopt changes incrementally with evidence rather than wholesale rewrites.

## 1. Language selection

| Language | Best use | Adoption |
|---|---|---|
| Python | AI orchestration, research, learning, automation, model integration | Primary |
| TypeScript | Typed responsive frontend, browser logic | Primary, incremental |
| JavaScript, HTML5, CSS3 | Existing UI, browser integration, layout and animation | Retain |
| SQL | Conversation, memory, approvals, storage | Essential |
| C/C++ | Native inference, audio/video/image engines | Prefer existing optimized libraries |
| Rust | Measured hot paths, bounded services, safe native adapters | Conditional |
| CUDA C++ | Supported NVIDIA GPU kernels | Hardware-dependent |
| WGSL | Supported browser GPU compute | Optional |
| PowerShell / Bash | Windows/Linux installation and authorized automation | Platform-specific |
| Go | Lightweight independent networking services | Optional |
| C# | Windows integration | Optional |
| Kotlin / Swift | Native mobile apps if needed | Optional |

## 2. Department technology matrix

| Department | Preferred and candidate technologies |
|---|---|
| UI | TypeScript, React, Vite, HTML5, CSS3; Tailwind, Zustand, TanStack Virtual where justified; PWA, Web Workers, WebAssembly, WebGPU |
| Backend | Existing Python/Flask; FastAPI/Uvicorn for justified async services; Pydantic; Rust Axum/Tokio for measured bottlenecks; SQLAlchemy/Alembic only if compatible with existing migration policy |
| Real-time communication | Existing SSE for text, WebSocket for bidirectional events where needed, WebRTC/Opus for audio, Web Audio/AudioWorklet; one common persisted timeline |
| AI inference | Ollama, llama.cpp, PyTorch, Transformers, ONNX Runtime; TensorRT, OpenVINO, vLLM when compatible; GGUF and Safetensors |
| Voice | faster-whisper or whisper.cpp, evaluated local multilingual TTS, Silero VAD, RNNoise/WebRTC audio processing, FFmpeg, C++/Rust native processing |
| Memory | SQLite WAL and FTS5; FAISS if semantic retrieval needed; PostgreSQL/pgvector or Qdrant only at justified scale; Redis/MessagePack optional |
| Research and learning | HTTPX, Beautiful Soup, Trafilatura, Playwright, Scrapy under approved scope; Sentence Transformers, FAISS, SymPy, NumPy, Pandas, APScheduler |
| Image/video | OpenCV, Pillow, libvips, FFmpeg, Real-ESRGAN, GFPGAN, Diffusers, ComfyUI, Segment Anything, PyTorch |
| Audio/music | FFmpeg, Librosa, SoundFile, PortAudio, Demucs, AudioCraft where licensed |
| 3D | Blender/Python API, Open3D, Three.js, WebGL/WebGPU |
| Documents | python-docx, openpyxl, python-pptx, ReportLab, PyMuPDF subject to license, Tesseract/PaddleOCR, LibreOffice headless, HarfBuzz, Noto fonts |
| Computer control | Python pathlib, psutil, PowerShell, Bash, Windows UI Automation, Linux AT-SPI, Rust/native adapters, Playwright; macOS Swift/AppleScript optional future |
| Security | Argon2id, TLS 1.3 where supported, AES-GCM where appropriate, Ed25519, SHA-256, OS keychain, ClamAV, Docker/Podman plus OS isolation, Git, GitHub Actions, Trivy |

All candidates require version pinning, license review, platform support, security review, dependency/resource analysis and tests. Do not introduce duplicate frameworks or services without a measured need. Containers alone do not authorize arbitrary code execution.

## 3. Hardware acceleration

| Hardware | Candidate runtime |
|---|---|
| Intel CPU | AVX2/AVX-512 where supported, oneDNN |
| AMD CPU | AVX2, optimized BLAS |
| ARM CPU | NEON, optimized native libraries |
| NVIDIA GPU | CUDA, cuDNN, TensorRT |
| AMD GPU | ROCm/HIP, Vulkan |
| Intel GPU | OpenVINO, SYCL |
| Intel NPU | OpenVINO supported models |
| Qualcomm NPU | QNN supported models |
| Apple GPU | Metal |
| Apple Neural Engine | Core ML supported models |
| Google TPU | XLA or compatible runtime |
| Browser GPU | WebGPU |

Detect actual hardware, driver, OS and model compatibility. CPU fallback, resource limits and explicit unsupported-device reporting are required. Mobile browser access does not require hosting large models on the phone.

## 4. Architecture and optimization

Admin -> common responsive UI -> authenticated shared communication/queue -> equal Male/Female personalities -> Python orchestration -> approved capability gateway -> optimized native/model engines -> local hardware and storage. Peer messages use the same timeline. All research and implementation approval constraints remain binding.

Voice: microphone consent -> Web Audio/AudioWorklet -> echo/noise processing -> VAD -> streaming ASR -> editable transcript -> authenticated recipient-bound job -> model streaming -> sentence-buffered TTS -> cancellable playback. Preserve visible microphone status and no raw audio retention by default.

Share loaded model weights where practical, but isolate context and KV state as required. Use model routing, evaluated quantization, streaming, asynchronous bounded workers, supported acceleration, scoped caches, chat/voice priority, lazy loading, virtualized history, backpressure and adaptive CPU/RAM/VRAM budgets. Prevent multimedia jobs from starving interactive chat. Profile before rewriting Python in Rust/C++. Measure actual end-to-end latency, throughput, memory, accuracy, resource contention and regression.

## 5. Provisional performance targets

| Metric | Target (not measured) |
|---|---|
| UI animation | 60 FPS on suitable devices |
| Typical local metadata API | <100 ms |
| Paginated chat opening | <500 ms |
| First audible voice response | <=2 seconds for simple requests on suitable hardware |
| Playback interruption | <=250 ms |
| Typical local memory lookup | <500 ms |
| Research | Non-blocking, bounded background work |
| AI-to-AI messages | Streaming/persistent with correct attribution |
| Multimedia | Hardware accelerated when supported |

Define benchmark hardware, model, quantization, context length, concurrency, dataset and cold/warm conditions. Record p50/p95 latency, throughput, memory/VRAM, failure rate and quality; report missed targets honestly. Test Windows/Linux and major desktop/mobile browsers.

## 6. Incremental adoption sequence

1. Preserve core Python/Flask/SQLite/HTML/CSS/JS and existing verified behavior; introduce TypeScript incrementally.
2. Verify local inference and shared-model resource management.
3. Integrate local voice and real-time communication after common-chat gates.
4. Profile and introduce Rust/C++/ONNX/native acceleration only where justified.
5. Select hardware runtimes after device detection and compatibility tests.
6. Integrate controlled research and knowledge retrieval.
7. Integrate multimedia and document engines.
8. Add permissioned OS adapters and automation.
9. Maintain security, isolated execution, signed/integrity-checked update packages and rollback throughout, not only at the end.
10. Extend versioned capability registry through approved research, cross-personality development and explicit activation.

These are adoption priorities, not replacements for S01–S12 milestones. No fixed maximum number of capabilities. New technologies may be proposed via common conversation, reviewed by Admin before AI-initiated research, benchmarked, separately approved for implementation, tested and activated. Do not replace a working technology merely because another is newer. See AI_CAPABILITY_EXPANSION.md and COMMON_COMMUNICATION_WORKFLOW.md.

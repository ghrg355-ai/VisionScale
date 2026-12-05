# EXP-001 — Local inference benchmarking
Status: In progress (2026-12-06).

## Source audit and decisions
- private_ai/models/private_ai.py restricts configured endpoints to loopback or the Ollama Docker service, and respond() returns response text rather than timing metrics.
- compose.yaml isolates Ollama on an internal network.
- tests/live_model.py covers both personality paths, but its loop is sequential; it does not establish concurrent quantization performance.
- Use a separate Admin-operated offline runner; no production route, permissions, model configuration, or network settings changed.
- References: https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench ; https://github.com/ollama/ollama/blob/main/docs/api.md ; https://github.com/EleutherAI/lm-evaluation-harness .
- Candidate quantizations: Q4_K_M, Q5_K_M, Q8_0 of one exact approved base revision. Verify upstream licence, conversion provenance, expected SHA-256, GGUF metadata and tokenizer/template parity manually before running. The runner records hashes and rejects duplicates, but does not establish provenance or quantization type.

## Procedure
Use Python 3.11+ and an approved local llama-bench executable. Run as an unprivileged Admin-operated process on an isolated machine with no sensitive data or network access. Do not run untrusted binaries. The tool itself does not enforce an OS sandbox.
```sh
python scripts/benchmark_local_llm.py --bench /approved/llama-bench --q4 /models/q4.gguf --q5 /models/q5.gguf --q8 /models/q8.gguf --base-revision APPROVED_REVISION --threads 4 --gpu-layers 0 --prompt 512 --generation 128 --repeats 5 --output exp001-cpu.json
```
Paths and thread count are examples; choose according to actual hardware. Use a new output path for each run; discard incomplete/empty output after failure. Preserve error logs. Use identical settings and runtime build for each variant. Repeat with rotated model order manually for order/thermal effects; initial runner uses fixed Q4/Q5/Q8 order. Record CPU/GPU/driver, available RAM/VRAM, power mode, context/batch configuration, and actual offload. Measure peak RAM/VRAM separately. Collect quality with a fixed held-out evaluation set, identical prompts and scoring; do not infer quality from speed.

## Verification
- Runner commit: 340b7761b8cbf82eb0bee1590d3592fe1cb5bdb5.
- Local Python 3.13.5 compilation passed; five parser validation cases passed; synthetic executable CLI test passed for all three fixture artifacts. Local tested Git blob matches uploaded source. Fixture numbers are NOT model performance.
- Local workspace: x86_64, 5 logical CPUs, Intel Xeon Platinum 8573C, approx. 5.8 GiB RAM; llama-bench, Ollama and nvidia-smi not found in PATH. Target Admin hardware unknown. No real GGUF files tested.
- No packages or models downloaded; no CI acceptance claimed.

## Substeps
| Step | Requirement | Status |
|---|---|---|
| .01 | Source audit | Initial audit complete |
| .02 | Benchmark technology research | Initial research complete |
| .03 | Hardware detection | Linux preflight implemented; target pending |
| .04 | Base model and licence | Candidate selected; pinned revision and Admin review pending |
| .05 | Quantized model provenance and integrity | Standalone preflight implemented; real artifacts and runner binding pending |
| .06 | Automated benchmark runner | Implemented; synthetic smoke pass |
| .07 | 4-bit live benchmark | Blocked |
| .08 | 5-bit live benchmark | Blocked |
| .09 | 8-bit live benchmark | Blocked |
| .10 | Accuracy comparison | Pending |
| .11 | CPU/GPU/RAM/VRAM analysis | Pending |
| .12 | Personality compatibility | Pending |
| .13 | Security and regression | Partial |
| .14 | Final report | Pending |
| .15 | Formal acceptance | Pending |

Acceptance requires all three real benchmark records, quality evaluation, comparable settings, memory measurements, personality-path regression and Admin review. No speed or accuracy claims yet.

## Phase 02 — hardware and model preflight
- Initial candidate: Qwen2.5-1.5B-Instruct; both official base and GGUF cards declare Apache-2.0. Sources: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct and https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF . Alternative SmolLM2-1.7B-Instruct: https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF . Defer Qwen2.5-3B due to Qwen Research licence: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF . No production model selected or approved.
- GGUF metadata codes 15, 17, 7 checked against https://github.com/ggml-org/ggml/blob/master/docs/gguf.md . Header declarations are not proof of tensor contents or common ancestry.
- Preflight source b0fea540ca7c5ac8861780a5252ca7351e3f5e77; regression tests d53fd2440e5260860a261d9dadffe1c85040598b. Seven local synthetic tests passed and both uploaded blob IDs match the tested source. No CI acceptance claimed.
- Linux workspace: 5 available logical CPUs, 6236819456 bytes reported RAM, 4294967296-byte cgroup memory limit. No llama-bench or Ollama in PATH; NVIDIA query unavailable. Windows/AMD/Intel GPU/NPU detection and target hardware verification remain pending.
- Run hardware-only: `python scripts/benchmark_preflight.py`. Run fixture tests: `python scripts/test_benchmark_preflight.py`.
- Copy exp001-model-manifest.example.json outside the repository, fill pinned upstream commits and hashes from independently reviewed source evidence and review reference; never use placeholder values. Run `python scripts/benchmark_preflight.py --manifest /approved/manifest.json --model-dir /approved/models` before the benchmark. Standalone validation checks local hashes and bounded little-endian GGUF v3 metadata; it does not authenticate the review, verify all tensors, establish model ancestry or bind approval to runner execution. Keep artifacts read-only and independently verify licence/provenance and executable. Runner integration remains pending.
- Next: integrate mandatory manifest validation and executable hash pinning into runner, add regression cases and cross-platform hardware support. Prepare actual approved model files and runtime on isolated target. No model downloads or installations performed.

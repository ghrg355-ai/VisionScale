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
| .03 | Hardware detection | Workspace checked; target pending |
| .04 | Base model and licence | Pending |
| .05 | Quantized model provenance and integrity | Partial: hashing implemented |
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

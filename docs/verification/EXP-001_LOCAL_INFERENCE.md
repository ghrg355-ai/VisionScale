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
python scripts/benchmark_local_llm.py --bench /approved/llama-bench --bench-sha256 REVIEWED_EXECUTABLE_SHA256 --manifest /approved/manifest.json --manifest-sha256 REVIEWED_MANIFEST_SHA256 --model-dir /approved/models --threads 4 --gpu-layers 0 --prompt 512 --generation 128 --repeats 5 --order q4,q5,q8 --output exp001-cpu.json
```
Paths and thread count are examples; choose according to actual hardware. Use a new output path on a filesystem supporting hard links; schema-2 output is published only after success and does not overwrite existing output. Preserve error logs. Use identical settings and runtime build for each variant. Repeat with rotated order using --order q5,q8,q4 and --order q8,q4,q5 to reduce order effects. Replace hash placeholders with independently reviewed hashes. Record CPU/GPU/driver, available RAM/VRAM, power mode, context/batch configuration, and actual offload. Measure peak RAM/VRAM separately. Collect quality with a fixed held-out evaluation set, identical prompts and scoring; do not infer quality from speed.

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
| .05 | Quantized model provenance and integrity | Mandatory manifest and executable hash checks implemented; real provenance pending |
| .06 | Automated benchmark runner | Schema 2 implemented; eight mocked orchestration tests passed |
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

## Phase 03 — manifest-bound runner and report integrity
- Reviewed upstream llama-bench JSON and sample timing schema: https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md . Reference subprocess behavior: https://docs.python.org/3.13/library/subprocess.html . No external code vendored.
- Runner commit a18e502df951220f9c1e4504a398fafd4d492fb6, test commit ab3efb4eaecf1732febae8e1acdb5465c12e1574. Mandatory manifest path and independently supplied manifest/executable SHA-256; model paths derived from manifest rather than independent CLI paths. Recheck artifacts before/after runs and preflight before publication. Six permitted order permutations in CLI, record hardware and per-model prompt/generation throughput. Verify sample counts and positive finite samples; publish complete JSON without overwriting on hard-link-capable filesystems.
- Local compilation passed and 8/8 orchestration tests passed. Tested runner blob 8b178c6ba2ffb930176960f5eeeec86405b59448 and test blob 3d533fac4e30851f20364d447fe59c9e283b0a5e match repository. Local test used a stand-in for preflight dependency; preflight, hardware and subprocess calls mocked. This is not real GGUF/inference integration or CI acceptance. Run from repository: python scripts/test_benchmark_runner.py .
- CLI breaking change: prior --q4/--q5/--q8/--base-revision arguments replaced with manifest and hash flags. Manifest review claims not authenticated by hashes alone; Admin must independently obtain and protect expected hashes, use read-only files, approved executable and dependencies, isolated unprivileged host. Hash checks do not eliminate concurrent modification races, validate executable dependencies, authenticate lineage, or provide OS sandboxing. Windows execution and hard-link compatibility not tested. No hardware detection extension, live quality tests, tokenizer parity or peak resource monitoring implemented in this phase. Real runtime/model availability remains blocked; no downloads or installations.
- Next: actual integrated preflight tests, CI, model provenance/tokenizer verification, target hardware detection, peak RAM/VRAM measurement, and real Q4/Q5/Q8 runs.

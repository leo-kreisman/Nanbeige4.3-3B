# Deployment research and acceptance procedure

## Verified model properties

Nanbeige4.3-3B has 22 physical layers executed twice, 8 KV heads, head dimension 128, and 44 logical KV layers. Weights are shared across loops, but attention state is distinct. Total parameters including embeddings are approximately 4B. The architecture is dense and looped, not MoE.

Official files: Q4_K_M 2.60 GiB, Q6_K 3.47 GiB, Q8_0 4.13 GiB, BF16 7.77 GiB. Q4 and Q6 use sensitivity-aware quantization, QAD and/or online RL-QAT. Q4's trained KV target is Q5_1/Q5_1; Q6's is Q8_0/Q5_1. Q8/Q8 is the broadly compatible starting point. Q5_1 kernels must be checked on the selected backend; do not assume every Flash Attention backend implements every type equally efficiently.

Theoretical FP16 KV payload per token is `44 * 2 * 8 * 128 * 2 = 180224 bytes` (176 KiB). At 32768 tokens this is 5.5 GiB. Q8_0 payload is approximately 2.92 GiB and Q5_1 approximately 2.06 GiB at the same context, before padding, metadata and buffers. An 8 GB decimal allowance equals 7.45 GiB. A supported 512K maximum does not mean it fits that allowance. Start at 16K; measure before moving to 32K.

## Runtime selection

1. **llama.cpp:** confirmed native `nanbeige` architecture; source explicitly expands logical layers while sharing physical tensors. Official GGUF card requires version >= v0.4.0. Pin the actual commit, inspect startup metadata, and run quality tests rather than relying on a version string alone.
2. **Strata:** current documentation centers on listed large MoE architectures. No confirmed Nanbeige4.3-3B implementation or matching performance measurement was found. Expert residency and CPU expert caches do not apply to this dense model. Strata now advertises Mac support, so older claims that it is universally NVIDIA-only are obsolete.
3. **RustingStrata:** published supported model list did not include Nanbeige. Rust itself is not a speed optimization; loop semantics, quantized kernels and cache handling must exist before a comparison is valid.
4. **mistral.rs:** checked the supported-model registry documentation; no Nanbeige entry was found. Generic Llama support is insufficient because this model requires distinct KV states for each loop.
5. **Official DFlash2:** an 872M-parameter, five-layer BF16 draft model (1.63 GiB), documented for SGLang and vLLM. Mean accepted lengths are not throughput multipliers. No verified GGUF/llama.cpp integration for this particular drafter was established. Do not rename it to Qwen or attach an unrelated drafter. Treat this as a future integration track, with extra memory and quality gates.

No reliable controlled evidence establishes the fastest backend for this exact checkpoint on an M3 with an 8 GB process allowance. The defensible baseline is native llama.cpp with the official GGUF; benchmark candidates locally before choosing a winner.

## Native conversion and compilation

`scripts/deploy.py build` compiles native C/C++ binaries for the selected backend. On macOS, the Metal backend is part of llama.cpp and consumes GGUF directly; it is not MLX. Use CPU only for comparison, not as an assumption about the fastest Mac path.

`scripts/deploy.py convert --hf-directory /path/to/checkpoint` converts a locally downloaded full checkpoint into BF16 GGUF using the pinned upstream converter. First install that checkout's conversion dependencies. This requires substantially more than 8 GB disk space and may exceed the target memory allowance during conversion; perform conversion on a preparation workstation. Validate `general.architecture=nanbeige`, physical block count 22 and loop count 2 in the resulting metadata, tokenizer and chat template. Compare greedy token output against the original reference across arithmetic, code, multi-turn and tools.

For production Q4/Q6 use the official pre-trained quantized artifacts. Running llama-quantize on independently converted BF16 is a separate PTQ experiment and does not recreate online RL-QAT. A Kindi-style format rewrite alone neither adds support nor guarantees speed. No custom packed kernel or new bare-metal model format has been implemented here.

## Test phases and selection gates

### Phase 1: provenance and correctness

Download a pinned revision with the helper. Keep SHA256 receipt and runtime revision. Confirm startup identifies nanbeige and both loops. Test non-thinking and thinking independently. For agents preserve previous thinking and keep tool definitions stable. Use the embedded Jinja template, and supply tools through the OpenAI request; the publisher recommends XML tool format. Validate actual parsed tool_calls and subsequent tool-result turns, not just text resembling XML.

### Phase 2: memory

Run Q4/Q8-KV at 16K, then Q4/Q5_1-KV, Q6/Q8-KV and Q6's mixed trained cache using manual flags. Repeat at 32K only when the 16K run passes. Use one slot and modest microbatches. Measure model buffers, KV allocation, compute buffers and host memory. On Macs count unified allocations once; adding host RSS to GPU allocation can double-count shared pages. On discrete GPUs report process host peak and GPU allocation separately and their sum when enforcing a combined 8,000,000,000-byte budget. An 8 GB VRAM-only constraint is different. Record swap growth and memory pressure; configurations that fit only through continuous swap fail the comfortable-use gate.

### Phase 3: throughput and useful latency

The helper's bench command reports synthetic prefill and generation at short prompts (512/4096), five repetitions, JSON to stdout. Its `--context` option applies to serving only; the synthetic benchmark does not validate a populated 16K or 32K history. Save output to results and compare real server requests at 4K, 16K and 32K populated prompts separately. Measure cold TTFT, warm TTFT, output tokens/s, total time, total thinking tokens, cached tokens, and code-test pass rate. Run one warm-up before five timed rounds. Keep prompts, seeds, output length and sampling fixed. Do not report prompt tokens as output speed.

### Phase 4: caching and agent reliability

Send an initial request, append its exact assistant response and a tool result, and send the continuation. Check the server-reported cached token count and prompt processing time. Change only a late suffix to verify reuse. Avoid changing timestamps or attribution text at the start of prompts. Keep sessions within their configured context and measure compaction separately. Cache quantization is not prefix caching; both need testing.

### Phase 5: choose configuration

Reject crashes, malformed tool calls, incorrect loop handling, sustained swap or budget overruns. Among passing candidates choose median end-to-end coding-task time with comparable test pass rate, not the highest isolated decode counter. Test Q4 versus Q6 rather than assuming smaller always means faster. Non-thinking reduces generated reasoning length but can lower hard-task quality; retain a thinking profile for difficult tasks. No 40/60 tokens/s claim is made by this package.

## Primary sources checked on 2026-12-16

- [Official model card](https://huggingface.co/Nanbeige/Nanbeige4.3-3B): OPD, evaluation and template controls. Publisher benchmark scores are not independent replications.
- [Official GGUF card](https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF): sizes, QAT targets, llama.cpp instructions.
- [Official architecture config](https://huggingface.co/Nanbeige/Nanbeige4.3-3B/blob/main/config.json): loop count and dimensions.
- [Native llama.cpp implementation](https://github.com/ggml-org/llama.cpp/blob/master/src/models/nanbeige.cpp): logical KV expansion and shared tensors.
- [Official DFlash2](https://huggingface.co/Nanbeige/Nanbeige4.3-3B-Dflash2): compatible engines and drafter size.
- [Strata](https://github.com/Niko1221/Strata), [RustingStrata](https://github.com/RustingStudio/RustingStrata), [mistral.rs registry](https://docs.mistralrs.dev/reference/supported-models/): current advertised compatibility.

## Release preparation

Commit source and documentation without models/vendor/build caches. Package the official model separately with its original Apache-2.0 license and notices, SHA256, pinned publisher revision, runtime revision, platform and measured results. If splitting release assets, hash both each part and the reconstructed GGUF; verify reconstruction before publishing. Upload remains pending the destination repository URL. Do not redistribute an unverified partial download.

## Published Q8 memory profiles

The Q8_0 artifact is 4,434,786,912 bytes (approximately 4.13 GiB). With 32K Q8_0/Q8_0 KV, theoretical weight plus KV payload is approximately 7.05 GiB before other buffers. Start with `python3 scripts/deploy.py serve --quant Q8_0 --context 16384 --kv q8_0`. Trial `--context 32768` only after checking allocation and swap. Q4_K_M at 32K is approximately 5.52 GiB with Q8 KV or 4.66 GiB with Q5_1 KV before buffers. These are estimates, not measured total allocations. An 8 GB decimal cap is 7.45 GiB. A dedicated 8 GB VRAM budget and an 8 GB unified-memory inference allowance are different constraints. No 70 tokens/s result is claimed for these profiles.

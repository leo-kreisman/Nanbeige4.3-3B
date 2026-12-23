# Latest findings: loop caches, memory limits and model-specific configuration

Updated: 2026-12-23. Read this before configuring Dory, Nanbeige or another GGUF model on an Apple Silicon machine with an 8–10 GB inference allowance.

## Corrections to common assumptions

A small weight file is not evidence of fast inference. Runtime memory includes weights, attention KV, recurrent state, scratch buffers and host allocations. Looped models reuse weights but perform additional computation. Layers do not gradually become active as a conversation grows: the selected loop policy already applies to each token. Longer context increases attention work and stored state. Compression or swap can add a separate slowdown; measure it before assigning a cause.

The user's reported M3 observations were approximately 19 output tokens/s for OxCoder, 14 for Bonsai, and Nanbeige declining from about 26 toward 7 or 3 as context filled. These are user reports, not controlled measurements from this workstation. They cannot establish a configuration fault by the installation agent, nor prove hardware limits alone.

## Nanbeige: confirmed inspected implementation

In llama.cpp source revision 002a12ad25503a93501b2e188c360029830a241a, src/models/nanbeige.cpp expands logical layer count by physical layers times loops before allocating layers/KV. It shares tensor references between loops but passes a different logical layer index to attention. Therefore weights are shared while KV entries are separate per loop.

The inspected implementation does not expose Dory's last_loop recurrent cache mode. This is a statement about that inspected revision, not every future fork. Check the actual installation's source/version before claiming support. Q8 or lower-bit KV storage reduces bytes per element; it does not merge loop caches. The earlier Nanbeige profile's cache-ram setting controls an additional prompt cache, not per-loop attention semantics. These are three different controls.

Do not apply dory2 metadata keys to Nanbeige. A true shared-last-loop adaptation would change which keys and values earlier loops attend to and needs model-specific implementation and quality validation. It is not an exact memory-layout optimization that can be assumed to preserve outputs.

## Dory 2.0: documented optional last-loop mode

NVIDIA's official Dory GGUF card documents both per_loop and last_loop. The launch examples use per_loop. A downloaded GGUF alone does not guarantee the memory-saving mode is enabled. Use the compatible Dory runtime and explicitly configure:

    --override-kv "dory2.num_loops=int:2,dory2.recurrent_kv_cache_mode=str:last_loop"

This keeps a single cache per recurrent attention layer, with each pass overwriting the previous pass's entries. It avoids multiplying that attention-cache footprint by the number of recurrent loops. It does not make total model memory constant, eliminate loop computation, stop cache growth with sequence length, or guarantee identical answers to per_loop. NVIDIA reports close quality in its experiments; reproduce relevant task checks.

This is documented for the Apple Silicon llama.cpp build at c7a2009584dce855eb7dece379010e89f1ceb521 in shan18/llama.cpp, nemotron-academia branch. Mac support here means native GGUF inference with llama.cpp's Metal backend. It does not require MLX. The complete isolated build and launch procedure is in DORY2-GGUF.md. Runtime-specific overrides must be verified in startup logs and by memory allocation comparison.

SuperBolt's mirrored GGUFs default to three loops. Our recommended first comparison explicitly overrides to two. One loop minimizes computation per generated token; additional loops may improve answers and reduce output length. Select by latency to a correct task result, not by decode speed alone.

## What was missing from a successful installation claim

Downloading the correct file and getting a health response are insufficient. An installation agent must record:

1. Exact model source, revision, quantization, size and verified checksum.
2. Exact backend source revision and local patches, correct model architecture support and native ARM64 build on Mac.
3. GPU detection and actual layer offload, not merely the requested command-line value.
4. Effective loop count and cache mode; compare allocation between per_loop and last_loop at the same loop count/context.
5. Configured context versus actually populated context, slot count, prefill batch sizes and output/reasoning limits.
6. Cold prefill, warm prefix reuse, decode tokens/s, end-to-end duration, physical memory, pressure and swap.
7. Correctness and tool-call behavior before/after optimization. Lower memory alone is not success.

Change one variable at a time. Do not replace a working OxCoder deployment while testing Dory. No M3 speed, 8GB fit or autonomous task-success claim has been established by merely mirroring these files.

## External memory is complementary

External intent memory keeps current objective, requirements, pending tasks and next actions small while preserving completed history on disk. It controls the active prompt, not the model's weight precision or recurrent-cache implementation. It can serve OxCoder, Dory, Nanbeige and Bonsai when their runtime supports the required template/tokenizer/tool interfaces.

The existing core is reusable; tools/intent_memory/run_profile.py remains deliberately pinned to Nanbeige. Start Dory with its own documented command, then validate the gateway and mandatory hooks. The isolated OMP launcher assumes a 16K server; do not connect that unchanged profile to a 4K Dory smoke-test server. A static startup prompt that already exceeds the budget must be reduced, not silently discarded.

## Provenance and next verification

Official Dory documentation: https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF
Inspected Nanbeige source: https://github.com/ggml-org/llama.cpp/blob/002a12ad25503a93501b2e188c360029830a241a/src/models/nanbeige.cpp
Quantizer comparison: https://huggingface.co/superbolt-labs/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16-GGUF

Follow INTENT-MEMORY-REPRODUCTION.md for the memory-controller tests. Its Linux 12-phase result remains evidence for Nanbeige under that controlled harness, not a Dory or M3 certification. Record new target-machine results separately and preserve failures.

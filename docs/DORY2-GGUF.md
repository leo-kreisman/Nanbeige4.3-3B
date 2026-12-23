# NVIDIA Nemotron Labs Dory 2.0 4B: GGUF mirror and deployment

This directory is an additional model distribution hosted temporarily in the Nanbeige repository. Dory is not Nanbeige and does not use the Nanbeige launcher or model hash. Research date: 2026-12-23. All mirrored files are unmodified SuperBolt community quantizations of NVIDIA's Dory 2.0 4B. NVIDIA's official GGUF is BF16, not these quantized files.

## Selection and quality evidence

| Variant | Exact bytes | Approximate GiB | Publisher mean KLD | Publisher GB10 native tokens/s | Intended comparison |
|---|---:|---:|---:|---:|---|
| SB-IQ4_XS | 2700164320 | 2.51 | 0.01864 | 42.6 | Smallest selected; bandwidth/speed candidate |
| SB-Q4_K_XL | 3022060768 | 2.81 | 0.01153 | 37.0 | Default memory/quality starting point |
| SB-Q5_K_XL | 3337813216 | 3.11 | 0.00432 | 34.7 | Quality-oriented compromise for about 316 MB more than Q4 |
| SB-Q8_0 | 4391730400 | 4.09 | 0.00079 | 28.7 | Higher-fidelity reference, larger memory requirement |

The quantizer reports these at three loops against BF16 over five domains. KLD measures distribution divergence, not the percentage of coding tasks retained. Its hardware results are publisher measurements, not independent reproduction, not M3 predictions, and not proof that Q4 is universally fastest. The same publisher reports speculation can slow its Q4 on GB10 and all tested variants on RTX 5090. More quantization does not guarantee more speed.

Start with Q4_K_XL for a balanced deployment; compare IQ4_XS when speed/headroom dominates and Q5_K_XL when coding correctness matters more. Q8 is included as requested for a fidelity comparison. No variant is certified as the optimal choice for the user's workload until measured on that workload. Model file size excludes KV, recurrent state, compute buffers and host overhead. An 8GB allowance is not an 8GB weight budget.

## Download and reconstruction

Release: https://github.com/leo-kreisman/Nanbeige4.3-3B/releases/tag/dory2-4b-gguf-v1

Download all numbered parts for ONE variant, manifest.json and reconstruct_dory2.py. Parts are raw byte chunks, not independently loadable GGUF shards. In that directory run, for example:

    python3 reconstruct_dory2.py --quant Q4_K_XL

Other choices: IQ4_XS, Q5_K_XL, Q8_0. Every part and the reconstructed whole file are SHA-256 checked; a failed check must stop installation. Budget disk space for both chunks and the resulting file until verification completes. Delete chunks only after successful reconstruction if desired.

Direct publisher download, with pinned revision and hash verification:

    python3 scripts/download_dory2.py

This downloads all four selected variants, approximately 13.45 GB total. The source lock lists exact hashes, filenames and revisions. Do not confuse NVFP4 checkpoints for vLLM with these llama.cpp GGUF files.

## Required backend

The official model card points to a Dory-enabled llama.cpp fork at a specific revision. An older Nanbeige/OxCoder executable may not understand Dory even if it accepts other GGUFs. Build in a separate directory; do not overwrite the existing working server.

    git clone --branch nemotron-academia https://github.com/shan18/llama.cpp.git vendor/llama-dory2
    git -C vendor/llama-dory2 checkout --detach c7a2009584dce855eb7dece379010e89f1ceb521

macOS ARM64, using llama.cpp's GPU backend (not MLX):

    brew install cmake openssl@3
    HF_UI_VERSION=b12110 cmake -S vendor/llama-dory2 -B build/dory2 -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=arm64 -DGGML_METAL=ON -DGGML_METAL_EMBED_LIBRARY=ON -DGGML_BLAS=ON -DGGML_BLAS_VENDOR=Apple -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=ON -DLLAMA_OPENSSL=ON -DOPENSSL_ROOT_DIR="$(brew --prefix openssl@3)"
    cmake --build build/dory2 --target llama-server --parallel 4
    build/dory2/bin/llama-server --list-devices

Install Apple's command-line tools first if missing. The official recipe also supplies an explicit SDK path with xcrun; use it if SDK autodetection fails.

Linux CUDA:

    HF_UI_VERSION=b12110 cmake -S vendor/llama-dory2 -B build/dory2-cuda -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON -DGGML_CUDA_GRAPHS=ON -DGGML_NATIVE=OFF -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=ON
    cmake --build build/dory2-cuda --target llama-server --parallel 4
    build/dory2-cuda/bin/llama-server --list-devices

Compiler, CMake, CUDA toolkit and compatible driver are prerequisites. Confirm that the intended GPU appears and that startup logs show actual offload. The build recipes are adapted from the official model card; no local Dory inference benchmark is claimed by this mirror.

## Conservative first launch

Use one slot and 4K populated-capacity testing first, then increase toward 16K only after memory and latency measurement. For the Mac build:

    build/dory2/bin/llama-server -m models/dory2/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16-SB-Q4_K_XL.gguf --alias dory --host 127.0.0.1 --port 18081 -ngl 999 --ctx-size 4096 --parallel 1 --batch-size 512 --ubatch-size 512 --cache-type-k f16 --cache-type-v f16 --flash-attn on --no-context-shift --jinja --reasoning on --temp 1.0 --top-p 0.95 --top-k 0 --min-p 0 --repeat-penalty 1 --override-kv "dory2.num_loops=int:2,dory2.recurrent_kv_cache_mode=str:last_loop"

For CUDA substitute the CUDA binary. The command uses the documented memory-saving last_loop mode instead of the official example's per_loop baseline. Explicitly setting two loops overrides SuperBolt's three-loop default. One loop minimizes compute per token; two is NVIDIA's suggested starting balance. Higher loop counts may improve quality and reduce output length while lowering decode throughput. Measure time to a correct completed task, not just tokens/s.

Keep the initial f16 cache for compatibility with the official recipe. Quantized K/V is a separate experiment: validate this specific backend's support and correctness before adopting it. Do not blindly copy Nanbeige QAT cache recommendations. If memory is excessive, reduce context and prefill batch sizes and measure again. Neither --no-context-shift nor last_loop implements external intent memory.

## What last-loop caching does, and what it does not do

Dory can retain only the last loop's keys and values for recurrent attention layers, rather than a separate cache per loop. It must be explicitly selected in the compatible runtime. It does not eliminate recurrent computation or all memory growth with context. NVIDIA reports quality close to the per-loop mode, not mathematical output identity.

In the Nanbeige backend inspected during our earlier work, physical weights are shared but each logical loop keeps its own KV index. There is no equivalent last_loop switch in that inspected implementation. Quantizing Nanbeige's KV lowers storage per value but does not share loop caches. Applying Dory metadata to Nanbeige is not an adaptation; an implementation and model-quality validation would be required.

## External intent-memory integration

The existing controller is reusable, but its pinned Nanbeige run_profile.py is not the Dory launcher. Start the Dory server separately, then validate /apply-template, /tokenize, chat output and tool calls before attaching the memory gateway. Confirm exact token-count agreement with real prompt usage and test updated requirements/completed-history preservation. The controller requires these capabilities; OpenAI compatibility alone is insufficient.

After validating a 16K server configuration, the existing isolated OMP launcher can point to http://127.0.0.1:18081 and model alias dory. Its configured context is 16K; do not attach it unchanged to the initial 4K server. Keep one coding worker and the explicit small tool allowlist. Documentation: INTENT-MEMORY-REPRODUCTION.md. No Dory end-to-end memory integration result is claimed here.

## Comparison protocol for the target machine

Record exact hardware, runtime commit, quantization, loop count, cache mode, populated context and generation settings. Compare all four variants at identical one-loop and two-loop settings. Test 512, 4096 and 16384 prompt tokens only where memory allows, with a fixed output allowance and at least three repeats. Separate cold prefill, warm-prefix prefill and decode. Record peak physical process-tree memory, swap and correctness on the same coding/tool tasks. On Apple unified memory do not blindly add overlapping CPU/GPU allocations.

Reject a candidate that swaps heavily or fails required tasks even if its first short response is faster. Prefer the smallest variant meeting the correctness target, then use measured end-to-end latency to choose between it and the next precision tier. A separate drafter is not included: it consumes additional memory and the published results do not establish a benefit within this Mac budget.

## Provenance and license

Base model and official BF16 card: https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF
Community quantization and reported comparison: https://huggingface.co/superbolt-labs/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16-GGUF
Alternative community sizes reviewed: https://huggingface.co/maternion/Nemotron-Labs-Dory2.0-4B-GGUF
Runtime reference: https://github.com/ggml-org/llama.cpp/pull/32766
License: https://openmdw.ai/license/1-1/

The mirror preserves OpenMDW-1.1 and both model cards as notices of origin. Quantization was performed by SuperBolt, not NVIDIA and not this repository. No weights were modified during mirroring. Source-lock and release manifests pin identities; publication receipts record uploaded asset sizes and GitHub digests.

### Optional resumable range transport

If the normal Hugging Face transfer is slow, scripts/download_dory2_ranges.py downloads exact 64 MiB HTTP ranges with bounded parallelism, validates Content-Range and final publisher SHA-256, and reuses completed range files on restart. It requires additional disk space for ranges plus reconstructed models. Run only one transport for these files at a time. Partial ranges are retried; no file is accepted solely by size.

## Publication verification

The dedicated release is public. Delivery contains four verified model files totaling 13,451,768,704 bytes, split into 28 numbered byte parts, plus six supporting assets. configs/dory2/release-manifest.json records all reconstruction hashes; configs/dory2/publication-receipt.json records the GitHub asset URLs, sizes and digests. Public access and the downloadable manifest were independently checked after publication. Download only the parts belonging to the desired variant; the parts are transport fragments, not directly loadable GGUF model shards. Reconstruct and verify the complete GGUF before launching llama.cpp.

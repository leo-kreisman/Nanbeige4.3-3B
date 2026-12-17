# Nanbeige4.3-3B DFlash2 GGUF

## Download and verify

Release: https://github.com/leo-kreisman/Nanbeige4.3-3B/releases/tag/nanbeige4.3-3b-dflash2-q4-k-m-v1

Download `Nanbeige4.3-3B-Dflash2-Q4_K_M.gguf` and `SHA256SUMS` into the same directory. This is a complete file, not split parts. On macOS run `shasum -a 256 -c SHA256SUMS`; on Linux run `sha256sum -c SHA256SUMS`. Move the verified GGUF into `models/`.

Official source: https://huggingface.co/Nanbeige/Nanbeige4.3-3B-Dflash2-GGUF

This auxiliary 872M-parameter drafter requires the main Nanbeige4.3-3B model. Upstream lists Q4_K_M at 490 MiB, approximately 514 MB. The screenshot's approximate 534 MB is not the authoritative file size. The release manifest records the exact bytes, upstream revision and SHA256. Official filename and bytes are preserved.

## Runtime and launch

Upstream requires llama.cpp >= v1.1.0 with native `nanbeige` and `draft-dflash2` support. Inspect `llama-server --version` and `llama-server --help`. Supporting the target model alone is insufficient. Use the specific DFlash2 implementation, not ordinary draft-model speculation.

Start with one slot and 16K context:

```sh
llama-server \
  -m models/Nanbeige4.3-3B-Q4_K_M.gguf \
  -md models/Nanbeige4.3-3B-Dflash2-Q4_K_M.gguf \
  --spec-type draft-dflash2 --spec-draft-n-max 7 \
  --host 127.0.0.1 --port 8080 --parallel 1 \
  --jinja --reasoning-format deepseek \
  -ngl 99 -ngld 99 -fa on -c 16384 \
  -ctk q8_0 -ctv q8_0 -ctkd q8_0 -ctvd q8_0 \
  --temp 0.6 --top-p 0.95 --top-k 20
```

For Q8, change the target filename to `Nanbeige4.3-3B-Q8_0.gguf`; retain the Q4 drafter. Eight positions comprise one anchor and seven proposals, so explicitly set seven instead of the documented default of three. For agents upstream recommends temperature 1.0 and `preserve_thinking=true` in `chat_template_kwargs`.

This is the llama.cpp GGUF workflow. On macOS, GPU execution uses its Metal backend; MLX is not required. GPU flags require a GPU-enabled build. A CPU-only build does not activate GPU acceleration.

## Test within an 8 GB allowance

1. Record runtime commit/version, model hashes, hardware, context, cache types and sampling configuration.
2. Establish a baseline with the same target and prompt, removing draft/speculation flags.
3. Launch the drafter configuration and confirm logs activate `draft-dflash2`. Loading only the target does not prove speculation works.
4. Keep prompts, output limits, thinking and sampling settings identical. Repeat at least three times; report median generation tokens/s, prefill time, time to first token, total elapsed time, accepted draft tokens and peak memory.
5. Test cold prompts and cached turns separately. Validate code using executable tests and check tool-call parsing and multi-turn behavior.
6. Test 4K and 16K populated contexts first. Attempt 32K only after confirming memory headroom without swap growth. Configured context is not populated context.
7. Keep speculation only if correctness holds and measured end-to-end latency improves. Draft overhead and poor acceptance may reduce speed.

Q8 target weights plus q8 target KV at 32K already total approximately 7.05 GiB before draft weights, draft cache and working buffers. Adding this drafter is not a verified fit in 8 GB. Start Q8 with a smaller context or use Q4 for headroom. Download size is not total runtime memory.

## Publication scope

The publisher verifies upstream LFS SHA256 and GGUF magic and includes the original model card and Apache-2.0 license. Publication does not establish a Mac speedup or an 8 GB fit. Run `HF_HUB_DISABLE_XET=1 python3 scripts/publish_drafter.py` with huggingface_hub installed and authenticated Git credentials to reproduce the mirror. Credentials stay in process memory.

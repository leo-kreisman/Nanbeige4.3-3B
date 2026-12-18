# Q3_K_L with DFlash2

## Selection and provenance

The target is `Nanbeige4.3-3B-Q3_K_L.gguf`, 2,307,783,584 bytes (2.31 decimal GB, 2.15 GiB), from https://huggingface.co/ngquocvinh/Nanbeige4.3-3B-GGUF at revision `9e2f08cf754a4bfee57768c5020596e693875787`.

The publisher describes imatrix calibration from the official BF16 checkpoint. Its small held-out WikiText comparison reports Q3_K_L top-1 agreement of 78.788% and mean KLD 0.409313, versus Q3_K_M 78.348% and 0.419779. Q3_K_L is the quality-oriented Q3 selection near the requested 2.4 GB ceiling among the compared variants. These publisher measurements do not establish best coding quality or fastest Mac execution. IQ4_XS is 2.38 GB but is a 4-bit variant, not Q3. Official Nanbeige GGUF releases do not currently list Q3.

This target is a community quantization, not the official QAD/RL-QAT Q4 release. DFlash2 does not restore precision lost through target quantization. The model is mirrored without further quantization.

The bundled drafter is the official `Nanbeige4.3-3B-Dflash2-Q4_K_M.gguf`, 513,918,176 bytes, revision `45d094369a6b9a069431a3b2dd83dcb8bd4d32fc`. Total target and draft files occupy about 2.82 GB before runtime caches and buffers.

## Download and reconstruction

Release: https://github.com/leo-kreisman/Nanbeige4.3-3B/releases/tag/nanbeige4.3-3b-q3-k-l-dflash2-v1

Download all target `.partNNN` assets, `manifest.json`, `reconstruct.py`, `SHA256SUMS`, and the complete DFlash2 GGUF into one directory. The target uses raw byte chunks because its full size exceeds GitHub's per-asset limit. Run `python3 reconstruct.py` (Windows: `py reconstruct.py`). It verifies every target chunk and the reconstructed target. Verify the drafter separately with the manifest SHA256, or run `shasum -a 256 -c SHA256SUMS` on macOS after reconstruction (`sha256sum -c SHA256SUMS` on Linux).

Place both complete GGUF files in `models/`. Git clone and git pull retrieve source and documentation, not release model assets.

## Launch

Use llama.cpp >= v1.1.0 with native nanbeige and draft-dflash2 support, as required by the official draft card. Verify those capabilities in your build. Start with one slot and 16K context:

```sh
llama-server \
  -m models/Nanbeige4.3-3B-Q3_K_L.gguf \
  -md models/Nanbeige4.3-3B-Dflash2-Q4_K_M.gguf \
  --spec-type draft-dflash2 --spec-draft-n-max 7 \
  --host 127.0.0.1 --port 8080 --parallel 1 \
  --jinja --reasoning-format deepseek \
  -ngl 99 -ngld 99 -fa on -c 16384 \
  -ctk q8_0 -ctv q8_0 -ctkd q8_0 -ctvd q8_0 \
  --temp 0.6 --top-p 0.95 --top-k 20
```

On macOS this uses llama.cpp's GPU backend when enabled; no MLX conversion is involved. For agents, upstream recommends temperature 1.0 and preserve_thinking=true in chat_template_kwargs.

## Validation and 8 GB budget

Compare identical prompts, output lengths and sampling settings with speculation disabled and enabled. Confirm draft activation in logs. Measure peak memory, prefill, time to first token, output tokens/s, acceptance and total task duration over at least three runs. Test code and tool calls for correctness. Evaluate cold and cached prompts separately.

Start at 4K/16K populated context, then test 32K only with measured headroom. Target q8 KV at 32K is approximately 2.92 GiB; the draft adds its own cache and verification buffers. File size alone does not establish an 8 GB runtime fit. Do not apply the official Q4 model's quantized-KV quality guarantees to this community Q3 target without evaluation. Speculation may slow execution when draft acceptance is low.

Publication verifies file provenance and hashes, not inference quality, a Mac speedup, or 8 GB compliance. See [DFLASH2.md](DFLASH2.md) for the general draft workflow. Reproduce this release with `HF_HUB_DISABLE_XET=1 python3 scripts/publish_q3_bundle.py`.

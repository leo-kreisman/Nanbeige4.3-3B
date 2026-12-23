# Nanbeige4.3-3B native GGUF deployment

Reproducible deployment workspace for macOS Apple Silicon and Linux/Windows PCs. Research checked on 2026-12-16. Documentation and scripts are in English.

## External memory: third-party tools audit

See the [market-tool comparison and real probes](research/market-memory-2026-12-23/README.md). Beads and Mnemopi were tested as existing MIT-licensed candidates. The earlier custom controller is experimental; this audit does not claim a completed production migration or automatic OMP context rotation.

## Recommended starting point

Use the **official Q4_K_M GGUF**, native llama.cpp, one request slot, Flash Attention, Q8 KV cache and a 16K context. Compare Q6_K and the trained Q5_1 KV targets after establishing correctness. No SSD weight offloading is needed for this small model when it fits the memory allowance.

The official Q4_K_M weights are available in the [verified model release](https://github.com/leo-kreisman/Nanbeige4.3-3B/releases/tag/nanbeige4.3-3b-q4-k-m-v1), split into six byte chunks with SHA256 and reconstruction instructions. Runtime performance validation remains pending.

See [research and implementation guide](docs/DEPLOYMENT.md). Run `python3 scripts/deploy.py --help` for commands. Python 3.10+, Git, CMake and a C++ compiler are required. CUDA builds additionally require the CUDA toolkit; Windows commands should run in WSL2 until native Windows packaging is tested.

## Quick start

```sh
python3 -m pip install huggingface_hub
python3 scripts/deploy.py build --backend metal
python3 scripts/deploy.py download --quant Q4_K_M
python3 scripts/deploy.py serve --quant Q4_K_M --context 16384
```

On NVIDIA PCs replace `metal` with `cuda`; `cpu` is also supported. `build` writes the exact source revision into `results/runtime-revision.txt`. Preserve that revision with all benchmark results. Use `--revision COMMIT` when reproducing a previous build.

## Native / bare-metal path

The compiled C/C++ llama.cpp executable directly consumes GGUF weights without a Python inference framework. This is the supplied native execution path. It is not a new standalone kernel implementation or a promise of additional speed from repacking weights. The official QAD/RL-QAT artifacts should remain intact.

For an independently converted BF16 GGUF use the conversion command described in the guide. Re-quantizing ordinary BF16 does **not** reproduce the official sensitivity-aware QAD/RL-QAT checkpoint.

## Model releases

- [Q4_K_M: six parts, verified reconstruction](https://github.com/leo-kreisman/Nanbeige4.3-3B/releases/tag/nanbeige4.3-3b-q4-k-m-v1)
- [Q8_0: nine parts, verified reconstruction](https://github.com/leo-kreisman/Nanbeige4.3-3B/releases/tag/nanbeige4.3-3b-q8-0-v1)

Download every numbered part plus manifest.json and reconstruct.py from the chosen release, then run the reconstruction helper. Q8 release instructions include Q8 KV with 16K initially and a measured 32K trial. See docs/DEPLOYMENT.md for the memory table and launch profiles. These are official unchanged GGUF weights for llama.cpp.

## DFlash2 speculative decoding drafter

The official Q4_K_M DFlash2 GGUF is mirrored as a single release asset. See [DFLASH2 deployment and validation](docs/DFLASH2.md) for download verification, compatible llama.cpp versions, launch commands and an 8 GB memory test procedure.

## Q3 target bundled with DFlash2

[Q3_K_L + DFlash2 deployment](docs/Q3-DFLASH2.md) documents the 2.31 GB community target, official 514 MB drafter, release downloads, reconstruction and memory validation. Model files are release assets and are not downloaded by git pull.

## External intent memory for a small active context

A local SQLite controller, mandatory OMP hooks and a llama.cpp gateway maintain current goals and task state while retaining completed history outside the active model window. The controlled Linux Q4 sequence passed 12 phases; this does not certify autonomous OMP completion or M3 memory usage.

- [Agent reproduction runbook](docs/INTENT-MEMORY-REPRODUCTION.md): pinned runtime, installation, connections, checks and migration.
- [Session audit](docs/INTENT-MEMORY-SESSION-AUDIT.md): all retained runs, corrections, calculations and limitations.
- [Sequential acceptance](docs/INTENT-MEMORY-SEQUENTIAL-ACCEPTANCE.md): cumulative coding criteria and measured accounting scope.
- [Controller operations](tools/intent_memory/README.md): state actions, hooks, checkpoint and recovery workflow.
- [Research comparison](docs/EXTERNAL-MEMORY-16K-RESEARCH.md): source evidence and competing approaches.

## Dory 2.0 4B GGUF (additional model)

[Dory deployment and quantization guide](docs/DORY2-GGUF.md) covers the separate NVIDIA Dory model, pinned community IQ4/Q4/Q5/Q8 files, required llama.cpp fork, explicit loop/cache settings and the external-memory integration gates. These files do not replace Nanbeige.

Latest configuration clarification: [loop caches and memory limits](docs/LOOP-CACHE-CLARIFICATIONS.md). Read this before copying cache flags between Dory and Nanbeige.

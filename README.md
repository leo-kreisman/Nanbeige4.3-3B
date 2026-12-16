# Nanbeige4.3-3B native GGUF deployment

Reproducible deployment workspace for macOS Apple Silicon and Linux/Windows PCs. Research checked on 2026-12-16. Documentation and scripts are in English.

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

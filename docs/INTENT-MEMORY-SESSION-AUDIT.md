# External Intent Memory — Session Audit, 2026-12-18

## Outcome and evidence boundary

The final controlled Nanbeige4.3-3B Q4 coding sequence passed 12 of 12 phases. It used 16 inference calls, four automatic repairs, and 15 wire-context reconstructions. This package publishes the controller, hooks, test harnesses, retained failed-run reports, final generated code, runtime lock and reproduction instructions. It does not claim fully autonomous long-running OMP development or measured performance on an M3.

The authoritative successful report is research/external-memory-2026-12-18/nanbeige-sequential.json. sequential-summary.json is its compact derivative. Earlier failures remain available. The protocol was refined between runs; these are development iterations, not a fixed-protocol statistical benchmark.

## Requirement and final architecture

Keep a 16,384-token model window small while preserving the objective, current requirements, pending work, dependencies, next actions and completed history outside inference memory. Completed work must not reappear as pending. New requirements supersede obsolete ones explicitly. Hooks and a gateway enforce mechanical transitions; a model cannot declare completion merely by saying it is finished.

The final implementation uses Python 3.10 standard library, SQLite WAL, filesystem artifacts, an OpenAI-compatible gateway, an OMP extension and the existing GGUF llama.cpp server. No embedding service, auxiliary language model, MLX conversion or cloud API is required. Research candidates were evaluated but are not runtime dependencies: Context Mode for output containment, Memory Keeper for persistent retrieval, and Beads Rust for dependency-aware task state. Their probes and source references are retained in the research directory and EXTERNAL-MEMORY-16K-RESEARCH.md.

## Evidence layers

| Layer | What ran | What it establishes |
|---|---|---|
| Controller regression | 32 Python tests, including transport and actual OMP with simulated upstream | State invariants, persistence, budgets, editor behavior, protocol integration |
| State continuity | Three real Q4 reconstructions with database reopen | EUR replaces USD, completed migration remains completed, endpoint stays next; 290 preflight and upstream tokens |
| Real OMP integration | OMP 17.3.5, real Q4, gateway and actual memory tool | Two inference calls and one read-only tool roundtrip; exit zero |
| Sequential coding | Real Q4 generates and repairs Python across twelve cumulative phases | Verified controlled continuation under forced wire rotations |

The mock transport test is not a model-quality measurement. The sequential runner owns task registration and checkpoint coverage; it is not the interactive OMP agent autonomously discovering all requirements. Database reopen and wire rotation are not equivalent to starting fifteen independent OMP sessions.

## Development runs and corrections

| Run | Completed phases | Recorded calls | Recorded model seconds | Sampled peak GiB | Outcome |
|---|---:|---:|---:|---:|---|
| 1 | 5 | 8 | 50.2423 | 5.2169 | Discount divided basis points by 1000 instead of 10000; generic feedback did not help |
| 2 | 1 | 4 | 9.2751 | 5.3640 | Negative string compared directly with integer; repeated faulty repair |
| 3 | 9 | 14 | 95.4896 | 6.3802 | A partial function response replaced the entire module, deleting approved functions |
| 4 | 11 | 15 | 119.4394 | 7.9759 | Malformed input raised KeyError rather than required ValueError |
| 5 | 0 | 0 completed records | 0 completed records | 8.1869 | Memory guard killed dedicated server; request timed out |
| 6 | 1 | 4 | 6.6608 | 4.8353 | No-thinking repair repeated the bad implementation |
| 7 | Interrupted | Incomplete | Unavailable | Unavailable | Unbounded reasoning consumed output allowance without final source |
| 8 | 12 | 16 | 193.1766 | 4.9573 | All cumulative checks passed |

Known completed attempt records across runs 1–6 and 8 total 61 calls and approximately 474.284 model-request seconds. This deliberately excludes incomplete run 7 and the in-flight failed call in run 5. It is not total session time or total inference cost. Intermediate exploratory calls and research probes are separate.

Corrections, in order of function rather than chronology:

1. Verification now returns expected and actual values and identifies the failing function from the traceback. Expected assertions were not relaxed to accept wrong answers.
2. The fixture editor applies complete named function definitions, preserves omitted definitions and combines imports. It rejects unsupported top-level code. It does not invent function bodies. This editor belongs to the sequential benchmark; it does not replace OMP's normal edit tool.
3. Response extraction selects the final syntactically valid Python block, handling responses that quote old and corrected code.
4. The Nanbeige template rejected multiple system messages. The controller appends its capsule to the original system message and removes only its own suffix on repeated preparation. Other multi-system/developer layouts may still need adaptation.
5. OMP discovered unrelated MCP tools despite --no-tools. An explicit active-tool allowlist reduced the measured serialized template request from about 50,422 to 6,677 characters in a minimal two-tool fixture. Characters are not tokens; a six-tool coding profile will be larger.
6. An extra prompt RAM cache could accumulate across runs. The final server explicitly uses --cache-ram 0, while preserving active-slot KV/prefix reuse. The earlier cache-disabled diagnostic does not prove cache corruption.
7. First attempts use thinking disabled and temperature zero. Repairs enable thinking, temperature 0.6, seed 42 plus attempt, a 4096-token output allowance and 120-second inference timeout. The server's 1024 reasoning-token budget leaves capacity for final code. Each phase permits at most five attempts.

## Final successful run, recalculated

- 12 phases completed, zero active tasks, 12 completion receipts retained.
- 16 model calls: eight phases passed immediately; four required one repair (finite-input validation, discount, invoice and final hardening).
- 15 reconstructed requests, including retries; exact preflight inputs ranged from 354 to 2364 tokens and matched every reported upstream prompt count.
- 193.176645793 seconds summed model-request duration. This includes reasoning and repair and is not a decode tokens/s benchmark.
- 372 memory samples at approximately 0.5-second intervals; peak 4.957271576 GiB, zero violations and zero monitoring errors.

The monitor sums server RSS, harness RSS and that server's NVIDIA allocation. It excludes short-lived verification children, kernel memory and filesystem page cache, and can miss short peaks. It is a sampled kill guard, not a cgroup or whole-machine hard cap. The M3 has unified memory; summing GPU and host allocations there can double-count. These measurements must not be relabeled as Mac results or a certified total 8GB footprint.

## Source and runtime identity

The runtime lock is tools/intent_memory/runtime-lock.json. The tested model is the 2,793,675,360-byte Q4_K_M file, independently rehashed during packaging. Its publisher revision and SHA-256 are pinned. The observed llama-server executable hash is recorded separately from its source revision.

The backend source checkout was at 002a12ad25503a93501b2e188c360029830a241a with seven modified files. The captured 160-line patch adds an optional MoE norm-reference parameter, default zero; it was not enabled for this dense Nanbeige experiment. The patch and upstream MIT notice are included for audit. A working-tree capture does not establish that this exact dirty tree produced the executable. Cross-platform rebuilds will not reproduce the Linux binary hash. Validate behavior using the provided tests, not a claim of bit-identical builds.

Measured software: Python 3.10.12, SQLite 3.37.2, OMP 17.3.5, Bun 1.3.11, Node 24.14.0, CMake 4.4.3, GCC 11.4.0, CUDA 12.8 and NVIDIA driver 580.159.03. The Linux host used an RTX 5060 Ti; CUDA_VISIBLE_DEVICES=1 selected its second card. That ordinal is not portable.

## Archive integrity and omissions

JSON run reports are the primary aggregate evidence. Per-stage raw response filenames were reused between development runs, so their remaining files are mixed-run diagnostic material, not a complete independently attributable transcript. No per-run provenance is invented. The sequential temporary database is removed after its report is saved; the report retains final state. Production state persists in the project directory.

The research directory includes synthetic test content and localhost endpoints, not user credentials or company project data. Source paths in older evidence identify the original workstation and are not deployment requirements. Model weights and compiled backend binaries remain outside Git; the model is downloaded from the pinned publisher or the existing repository releases and verified by hash.

## Remaining acceptance gates

Run real autonomous OMP coding tasks through several rotations; verify that requirement capture and checkpoint acknowledgement occur correctly without the fixture owning them. Coordinate OMP's native compaction with wire-context rotation. Validate the interactive launcher, crash recovery, total process-tree memory and sustained generation speed on the target Mac. Evaluate tool-catalog size and populated context, not only the configured 16K maximum. Passing controlled tests establishes the measured capability, not universal semantic memory equivalence.

See INTENT-MEMORY-REPRODUCTION.md for the operational procedure and tools/intent_memory/README.md for every lifecycle/state operation.

# Development log

## Session Handoff — 2026-12-16

- **Goal:** Prepare Nanbeige4.3-3B GGUF/native deployment structure for an 8 GB allowance and research runtime acceleration.
- **Failed Paths:** Download and clean upstream clone were interrupted by a server restart. The existing llama.cpp-fresh checkout has unrelated modifications and was deliberately not changed. No model inference benchmark completed.
- **Final Solution:** Added native build/download/provenance/conversion/serve/benchmark helper and detailed deployment research. Use official QAD/RL-QAT GGUFs, native nanbeige architecture and explicit cache settings. Documented unsupported runtime candidates and separate DFlash2 integration requirements.
- **Unresolved:** Finish clean checkout/download, compile, validate helper commands against that exact revision, run correctness and memory/performance matrix, and upload after the destination GitHub repository is supplied. No custom kernel conversion or measured speedup is claimed.

## Session Handoff — GitHub publication

- **Goal:** Publish the prepared deployment package to leo-kreisman/Nanbeige4.3-3B.
- **Failed Paths:** GitHub CLI is unavailable; model download from the interrupted session is incomplete.
- **Final Solution:** Preserve the existing main history and publish the source/documentation through Git.
- **Unresolved:** Complete and verify model download before creating split model release assets; runtime benchmarks remain pending.

## Session Handoff — Credential session recovery

- **Goal:** Complete the authorized GitHub push using cached credentials.
- **Failed Paths:** The tool process lacked the desktop D-Bus/display session; cache-only fallback and SSH were unnecessary alternatives.
- **Final Solution:** Passed the existing user-session D-Bus address, XDG runtime directory and display to Git Credential Manager without modifying global configuration or exposing credentials. Commit 377af93 was pushed successfully.
- **Unresolved:** Model download, runtime validation and split release assets remain pending; this push publishes source and documentation only.

## Session Handoff — Model release publication

- **Goal:** Publish actual official Q4 and Q8 model weights as split release assets.
- **Failed Paths:** Publisher repositories did not include LICENSE files; an external license fetch stalled. Used the standard Apache-2.0 license text and preserved the original model card. Parallel Q8 downloading reduced upload bandwidth; serialized transfers.
- **Final Solution:** Q4 official SHA256 verified; six parts reconstructed locally with identical hash. All 12 release assets uploaded and release published at nanbeige4.3-3b-q4-k-m-v1. Added reproducible publisher.
- **Unresolved:** Q8 pipeline is running; confirm its release and reconstruction before claiming completion. Runtime benchmarks remain unmeasured.

## Session Handoff — Both model releases complete

- **Goal:** Publish Q8 after Q4 with explicit Q8 cache and 16K/32K instructions.
- **Failed Paths:** Xet downloads were slow; switched Q8 to direct HTTP.
- **Final Solution:** Published Q4 (2,793,675,360 bytes, six parts) and Q8 (4,434,786,912 bytes, nine parts). Verified official whole-file SHA256, per-part hashes and local reconstruction for both. GitHub API confirmed all asset sizes before publishing each draft. Included cross-platform reconstruction helper, manifest, checksum list, original model card and Apache-2.0 license. Updated deployment guide and release links.
- **Unresolved:** Runtime throughput and actual memory-fit measurements remain pending; no speed guarantee or 32K-under-8GB claim is made.


## Session Handoff — 2026-12-16 — Official DFlash2 GGUF mirror

- **Goal:** Download and publish the official Nanbeige4.3-3B DFlash2 Q4_K_M auxiliary GGUF requested in the screenshots.
- **Failed Paths:** Earlier sandboxed requests failed DNS resolution before authentication. After network permission changed, git ls-remote succeeded. A documentation-generation JavaScript syntax error was corrected using apply_patch.
- **Final Solution:** Added scripts/publish_drafter.py and docs/DFLASH2.md. Downloaded 513918176 bytes from official revision 45d094369a6b9a069431a3b2dd83dcb8bd4d32fc; verified SHA256 f6973fb3f00262bf5af11c53a8883038ceecdef25dcd275970edb272fdd00b85 and GGUF magic. Publisher uses cached Git credentials and publishes one GGUF plus provenance, license and English deployment instructions.
- **Unresolved:** Inference speed, acceptance and memory fit must be measured on the deployment machine; publication is not a performance benchmark.


## Session Handoff — 2026-12-18 — Q3 plus DFlash2 bundle

- **Goal:** Mirror a quality-oriented Q3 target near 2.4 GB together with the official DFlash2 drafter.
- **Failed Paths:** Official Nanbeige GGUF metadata contains no Q3 files. IQ4_XS at 2.38 GB is not Q3, so it was not substituted.
- **Final Solution:** Selected ngquocvinh Q3_K_L, 2307783584 bytes, pinned revision 9e2f08cf754a4bfee57768c5020596e693875787, SHA256 77bada760de9a5520947e37f5bdb8845d8fae7a6cccd6fd308f0cf1d0e6808de. Its publisher reports higher top-1 agreement than the other compared sub-2.4 GB Q3 variants. Added a release publisher with 512 MiB target chunks and the full official Q4_K_M DFlash2 drafter, both checked against upstream LFS hashes. English documentation distinguishes community quantization from official QAD/QAT and includes reconstruction and validation procedures.
- **Unresolved:** No independent coding benchmark, draft acceptance test, Mac throughput measurement or 8 GB runtime-fit claim is established by mirroring these files.

- **Publication verification:** Release nanbeige4.3-3b-q3-k-l-dflash2-v1 published successfully with 13 assets. Local reconstruction passed the full-file SHA256 check. Public unauthenticated release and range-download checks confirmed access to the target first part and complete drafter.

## Session Handoff — 2026-12-18: External memory research
- **Goal:** Research a small 16K active context with persistent information across compaction for local Nanbeige.
- **Failed Paths:** Old Letta local-provider/context-window and Mem0 llama_cpp URLs returned 404; no current direct integration claimed from them. Context-mode tools were not exposed in this session; bounded Node processing used.
- **Final Solution:** Reviewed primary documentation through gstack browse. Recommend Pi auto-compaction plus Context Mode local searchable tool outputs, backed by full transcript and durable state. Recorded budgets and validation criteria in docs/EXTERNAL-MEMORY-16K.md.
- **Unresolved:** No installation, benchmark, commit or push requested or performed. Validate tool use, recall and memory on Nanbeige before deployment.

## Session Handoff — 2026-12-18: OMP startup-context audit
- **Goal:** Investigate whether OMP requires 22K initial tokens and how to run Nanbeige with smaller active context.
- **Failed Paths:** No remote Mac configuration available; no diagnosis or throughput inferred. Initial source search used an incorrect compaction directory, corrected to packages/agent/src/compaction. Context-mode, recall_memories and map_repo tools were unavailable; processed bounded source excerpts in Node.
- **Final Solution:** Read official web documentation with gstack and inspected main 228372bd482b4e2fbcb127155fd364c497c9a782; cross-checked features in v19.8.2 e3b95344b3f24c7bbe42c9e482b05419cd337a00. Found configurable tool catalog, prompt export/accounting, native compaction and experimental persistent notes/new_context. Wrote docs/OMP-SMALL-CONTEXT-AUDIT.md with staged diagnostics and validation. No fixed 22K requirement established.
- **Unresolved:** Measure installed Mac version and actual initial request, distinguish reserve from input, validate Nanbeige recall/tool use across rollovers. No runtime changes, commit, push or inference benchmarks performed.


## Session Handoff — 2026-12-18: Intent-oriented external memory

- **Goal:** Research and implement a deterministic external workflow for small local-model contexts, preserving current goals, future work and historical completion evidence under a proposed 16K request budget.
- **Failed Paths:** A memory MCP alone does not control host rollover. Memory Keeper returned 132,871 bytes despite a 1,000-token setting. Context Mode's tested snapshot retained an old completed request. A real OMP fixture initially waited on inherited stdin; closing stdin fixed startup. OMP 17.3.5 imported unrelated MCP tools despite disabled built-ins and a configuration overlay, causing roughly 50KB serialized template requests; explicit session-start active-tool selection reduced the fixture to roughly 6.7KB. Initial broad Context Mode-plus-memory recommendation was superseded by an independent intent/state controller.
- **Final Solution:** Added tools/intent_memory: SQLite task/goal state, dependency-ready frontier, revision checks, acceptance-command evidence, immutable historical events and artifacts, completion receipts, bounded reads, checkpoint coverage acknowledgments, paired-tool-aware request rotation, real llama.cpp template/tokenizer preflight, local OpenAI streaming gateway, two MCP tools and an OMP extension. Twenty-four automated tests passed, including real HTTP/MCP processes and an isolated OMP 17.3.5 tool-call roundtrip with a simulated upstream. Separately tested Memory Keeper, Context Mode's actual snapshot functions and a checksum-verified Beads Rust 0.7.6 binary. Research and results are in docs/EXTERNAL-MEMORY-16K-RESEARCH.md and research/external-memory-2026-12-18/.
- **Unresolved:** No real Nanbeige inference, M3 memory bound or output-throughput claim. Validate the real tokenizer/template against upstream usage, real coding tool profiles, task quality over multiple rollovers, native OMP compactor interaction, and mandatory hooks on the target installed version. Semantic completeness of the structured goal/task checkpoint cannot be guaranteed by deterministic transport; acknowledgment is enforced but content quality requires task evaluations. The controller does not automatically repair a missing semantic checkpoint with another model. No live Mac configuration changed and no commit/push performed in this session.


## Session Handoff — 2026-12-18 — Real-model intent memory validation

- **Goal:** Validate and package deterministic external task memory for a small-context local GGUF coding worker.
- **Failed Paths:** The real Nanbeige chat template rejected separate original-system and state-system messages. The simulated upstream did not expose this.
- **Final Solution:** Preserve the original system content and append one removable state suffix; add an idempotency regression. Three real Nanbeige Q4 reconstruction probes passed with exact 290-token preflight/server agreement. A real OMP tool roundtrip also passed. Added isolated OMP launcher and reproducible live probes. Infrastructure suite: 25 passing tests. All artifacts are English.
- **Unresolved:** Autonomous multi-task coding after repeated rotations; semantic coverage cannot be proved from acknowledgement alone; proactive recovery at a missing-checkpoint boundary; OMP native compaction coordination; enforced 8GB accounting and M3 validation. No commit/push performed for this task.

## Session Handoff — 2026-12-18 — Sequential coding acceptance completed

- **Goal:** Finish real-model sequential coding and rotation tests, repairing failures rather than stopping at smoke tests.
- **Failed Paths:** Generic assertion output caused repeated incorrect basis-point arithmetic; multi-block repair replies needed a proper source extractor; whole-file replacement deleted omitted working functions; no-thinking repairs repeated incorrect code; unrestricted thinking exhausted output without code; repeated server prompt caching exceeded the observed 8 GiB guard. Failed run reports were preserved.
- **Final Solution:** Deterministic named-function editor, syntactic code-block extraction, explicit expected/actual failure diagnostics, bounded targeted repair with thinking, 1024-token server reasoning budget, Q8 KV cache, and additional RAM prompt cache disabled. Final real Nanbeige Q4 run passed 12/12 cumulative phases in 16 requests, with 15 rotated requests, 12 preserved completion receipts and no active tasks. Preflight and upstream counts matched. Observed monitored peak: 4.9573 GiB; 372 samples; no guard violation. Regression suite: 32 passing tests.
- **Unresolved:** The benchmark harness registers requirements and acknowledges coverage; fully autonomous OMP requirement capture and long-lived native session compaction remain separate acceptance targets. Memory accounting excludes verification subprocesses and kernel/page-cache overhead, so it is not a hard whole-system 8GB certification or Mac measurement. No commit/push requested or performed in this task.

## Session Handoff — Reproducible intent-memory publication, 2026-12-18

- **Goal:** Publish the complete external-memory controller, research, failed and successful controlled tests, and an English agent-oriented reproduction guide in the Nanbeige repository.
- **Failed Paths:** Generic repair feedback, whole-module replacement of partial responses, multiple system messages, unintended OMP MCP discovery, additional prompt RAM cache growth and unlimited reasoning prevented earlier acceptance. Eight development iterations and their evidence boundaries are documented in the session audit. The first packaging inspection attempted to read an executable as text; no binary content was included in the artifacts.
- **Final Solution:** Preserve revision-bound current intent in SQLite with archived history, mandatory OMP hooks and exact-token gateway budgets. Use cumulative verification and AST-preserving fixture edits, bounded repair reasoning, Q4 GGUF, 16K context, one slot, Q8 KV and zero additional RAM-cache budget. Final controlled run: 12/12 stages, 16 calls, 15 wire reconstructions, 193.1766 model seconds, sampled peak 4.9573 GiB. Packaging reran 32 tests successfully and verified the pinned model hash and server-profile preflight. Added runtime lock, captured backend patch/license, full audit and installation/migration runbook.
- **Unresolved:** Autonomous long OMP sessions, interactive launcher acceptance, native compaction coordination, full process-tree hard memory enforcement and M3-specific memory/latency validation remain separate gates. The sampled Linux result is not a Mac measurement. Source-tree provenance does not prove the original binary was built from the captured dirty tree.

## Session Handoff — Dory GGUF and loop-cache clarification, 2026-12-23

- **Goal:** Mirror selected Dory 2.0 4B GGUF variants in this repository and make new cache/runtime findings explicit for installation agents.
- **Failed Paths:** Initial model name needed confirmation. Official GGUF provides BF16 only; low-bit files are community conversions. Initial Xet transfer was slow and HTTP transfer was attempted. No claim of completed weight upload is made by this handoff.
- **Final Solution:** Pin SuperBolt IQ4_XS, Q4_K_XL, Q5_K_XL and Q8_0 files, preserve OpenMDW-1.1 and origin cards, verify source/part/remote hashes, publish dedicated release assets. Document required Dory runtime, explicit loop count and last_loop cache, separate Nanbeige semantics, startup checks and external-memory integration gates.
- **Unresolved:** Weight transfers/publication are still in progress at this documentation checkpoint. No Dory inference speed or M3 memory result has been measured. Complete upload receipts and verify remote release before declaring model delivery finished.

Transfer follow-up: added a resumable HTTP range transport after serial per-file transfers remained slow. The helper checks exact range responses and final model hashes. Published documentation remains separate from the pending binary release.

## Session Handoff — Dory model delivery completed, 2026-12-23

- **Goal:** Deliver the selected Dory GGUF weights and reproducible loop-cache instructions through the Nanbeige repository.
- **Failed Paths:** Initial Xet and serial HTTP transfers were slow. Parallel exact-range downloads completed successfully. GitHub's tag lookup did not expose the draft release during a separate check; the publisher now also searches the release list before creating a draft on retry. No credential issue blocked the authenticated upload.
- **Final Solution:** Downloaded and verified all four pinned SuperBolt models against their publisher SHA-256 values: 13,451,768,704 weight bytes. Uploaded 28 numbered weight parts plus six supporting assets to the public dory2-4b-gguf-v1 release. Every part's GitHub digest and size matches the local manifest. An unauthenticated API check confirmed public visibility and all 34 assets; an unauthenticated download of manifest.json matched the committed manifest and its digest. Retained source lock, release manifest, publication receipt, OpenMDW license, both upstream model cards, reconstruction helper, and detailed runtime/cache guidance. Reconstruction and corruption-rejection tests passed; Python syntax and git whitespace checks passed.
- **Unresolved:** No Dory inference benchmark, M3 memory certification, or end-to-end Dory/OMP/external-memory acceptance run was performed. The publisher's quality and throughput table is external evidence, not a measurement on the user's Mac. Future agents must use the pinned compatible Dory runtime, explicitly choose loops/cache mode, and run the documented correctness, context and memory gates before recommending a winning quantization.


## Session Handoff — 2026-12-23: market memory tools and workstation load

- **Goal:** Replace the assumption that a custom controller satisfies the requirement for existing maintained software; test market tools and diagnose workstation slowness.
- **Failed Paths:** Beads probe initially compared IDs inside dependency metadata; corrected to top-level IDs. Memory Keeper and Memory Service returned oversized records. Mnemopi default same-file bank isolation failed the fixture. Global Bun was too old for the tested package.
- **Final Solution:** Tested upstream Beads 1.4.2 workflow with embedded Dolt; tested Mnemopi 19.8.2 SQLite persistence, updates, forget, previews and per-project database isolation. Installed Beads locally and used isolated runtimes for other probes. Recorded results, licenses, source links and reproduction steps. Found desktop Git packing model transport chunks, lowered its priority and locally excluded the untracked cache. The process later exited.
- **Unresolved:** No production migration or mandatory OMP rotation hooks installed in this audit. Validate real model tasks, rendered token budgets and migration/rollback. Revisit Mnemopi wrapper scoping and newer versions. No M3 benchmark or Codex interaction-latency benchmark was performed.

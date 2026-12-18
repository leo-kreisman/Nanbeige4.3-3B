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

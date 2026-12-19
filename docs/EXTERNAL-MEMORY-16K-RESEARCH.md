# External Memory for a 16K Local Coding Agent

Research date: 2026-12-18. Target: Nanbeige GGUF through llama.cpp, approximately 8 GB total inference allowance, with OMP as an optional host. All measurements below distinguish storage/controller tests from model evaluations.

## Decision

Implement an **independent intent-oriented controller with SQLite, mandatory lifecycle hooks, task dependencies and bounded request assembly**. The initial Context Mode + memory-store recommendation was revised after the requirement for deterministic, future-oriented task state was clarified. Context Mode is an optional observation-storage component, not a required dependency. Keep inference in the existing llama.cpp runtime.

The implementation is available in [tools/intent_memory](../tools/intent_memory/README.md). Twenty-four automated tests passed, including a real OMP 17.3.5 process using a simulated local model. This does not establish Nanbeige task accuracy or M3 performance. Installing one MCP server alone does not provide the full workflow. Context Mode supplies much of the plumbing; it does not establish task completion semantics, guarantee the agent will search, or eliminate a host's oversized startup prompt. The controller must enforce those properties.

MCP Memory Keeper is a useful lightweight alternative when explicit saved state and checkpoints matter more than automatic tool-output interception. It passed infrastructure tests here, but its configured response limit did not bound a single oversized value. Do not expose unrestricted retrieval directly to a 16K model.

The user's latest requirement is authoritative: **only current unfinished work belongs in active memory**. Completed, cancelled and superseded instructions must disappear from the actionable view. Preserve a short completion receipt when useful. Historical logs remain on disk as evidence, not as instructions to repeat the work.

## What this changes

A small context becomes a working set. The repository, journal, task state and large tool results remain external. At a rollover, the next model request receives current constraints, the current task and next step, a bounded recent exchange, and bounded retrieved evidence. It does not receive the entire old transcript.

External memory is not weight offloading, a larger KV cache, a model conversion, or direct attention over disk. Retrieved text still consumes tokens. Prefix caching helps repeated prefills but does not make a long populated attention window free. This work targets prompt growth and continuity; it does not establish a new output-tokens/s number.

## Evidence and applicability

| System or study | What is demonstrated | Limitation for this deployment |
|---|---|---|
| [MemGPT](https://arxiv.org/abs/2310.08560) | Tiered memory and controlled movement between active context and external storage; long-document and multi-session experiments | Architectural precedent, not a Nanbeige/M3/16K validation |
| [The Complexity Trap](https://arxiv.org/abs/2508.21433) | SWE-agent/SWE-bench Verified comparison across five model configurations; observation masking approximately halves cost while matching or sometimes exceeding summarization solve rate; hybrid approach reduces costs further | Supports removing old observations instead of repeatedly summarizing everything; does not prove arbitrary small models retain all task requirements |
| [LCM paper](https://papers.voltropy.com/LCM) | Immutable originals, hierarchical summaries, retrieval, deterministic orchestration; Volt 74.8 versus Claude Code 70.3 average on reported OOLONG evaluation using Opus 4.6 | At 8K and 16K Claude Code slightly leads; gains also involve LLM-Map, not memory alone; authors discuss public TREC-data contamination; cannot extrapolate to Nanbeige |
| [Lossless-Claw](https://github.com/Martian-Engineering/lossless-claw) | Installable OpenClaw context engine implementing an immutable store, summary DAG and retrieval | OpenClaw-specific, not a drop-in OMP MCP; default 20K leaf chunks and 64-message tail require redesign for 16K |
| [Hindsight](https://arxiv.org/abs/2512.12818) | Reports 39% to 83.6% LongMemEval improvement with an open 20B backbone; larger-model results 91.4% LongMemEval and 89.61% LoCoMo | Different models/tasks; extraction, embedding, reranking and database resources need measurement; no basis for assuming they fit the same 8GB allowance cheaply |
| [MCP Memory Service benchmarks](https://github.com/doobidoo/mcp-memory-service/blob/main/docs/BENCHMARKS.md) | Published retrieval evaluations and local latency measurements; LongMemEval-S session Recall@5 86%, Recall@10 93% | Retrieval recall is not answer accuracy. LoCoMo Recall@5 is only 49.7%. An update benchmark reports weak newest-first retrieval; default semantic dedup can reject corrected information |
| [Context Mode](https://github.com/mksglu/context-mode) | Current OMP integration, SQLite FTS5, tool-output interception, bounded session snapshots, published real-host hook tests | Hook delivery and byte savings do not prove task solve rate; nine tools add schema overhead; task lifecycle needs an authoritative layer |
| [MCP Memory Keeper](https://github.com/mkreyman/mcp-memory-keeper) | SQLite state, checkpoints, restart recovery, configurable tool profiles | No autonomous rollover by itself, no published Nanbeige continuity benchmark; oversized-value response limit failed our test |
| [Headroom limitations](https://docs.headroomlabs.ai/docs/limitations) | Structured tool-output reduction, recoverable originals and prefix-aware compression | Current history-dropping/rolling-window features are retired; preserving an oversized system prompt does not solve startup consumption; not the primary memory controller |

These are primary-source claims unless explicitly marked as measurements in this report. Vendor demonstrations, stars and production testimonials were not treated as proof of correctness on the target model.

## Why Context Mode is the first integration candidate

Inspected version: 2.2.22, commit 7bafae02b107cc03320e7e0d94106992550e0b93.

[OMP integration ADR](https://github.com/mksglu/context-mode/blob/7bafae02b107cc03320e7e0d94106992550e0b93/docs/architecture/adr/0026-omp-host.md) documents actual OMP 18.20.0 host tests, including macOS arm64, with a local fake model. These demonstrate event wiring, not reasoning quality. The current README describes cross-platform CI for installation, hooks and MCP handshakes.

The integration appends its system block rather than replacing OMP's instructions. Earlier versions had a prompt-replacement bug. Pin and test a release containing the dedicated OMP integration; do not assume an old installed plugin behaves like current source.

The published integration increased the tool schema from 17,537 to 25,714 bytes, adding 8,177 bytes. Bytes are not tokens. Measure the complete serialized request with the actual model tokenizer. A plugin that saves large results can still increase startup cost.

The [compaction ADR](https://github.com/mksglu/context-mode/blob/7bafae02b107cc03320e7e0d94106992550e0b93/docs/architecture/adr/0009-compaction-and-memory.md) describes a deterministic 2,048-byte snapshot, source pointers and retrieval. Its live experiments also record zero post-reset retrieval calls in several tested arms despite instructions to call the memory tools. This is direct evidence against relying exclusively on model initiative.

The local plugin is distinct from the hosted Context Mode Gateway. This design requires the local plugin and local storage, not the paid gateway or cloud memory service.

## Tests performed in this investigation

Artifacts: ../research/external-memory-2026-12-18/.

### Memory Keeper MCP process test

Pinned source: 4f33fb6e79fb787e555d06feb91c2c5a3de26df3, package 0.14.1. A real stdio MCP server was compiled and run with an isolated temporary database on this Linux workstation, Node 24.14.0. No model or live user session was involved.

- Minimal profile exposed 8 tools, 5,950 bytes of serialized tools/list JSON. This is not a model-token measurement.
- Same-key correction changed port 9443 to 9553; current retrieval returned the corrected value without the old value.
- Checkpoint and task state survived server termination and restart.
- Sampled server RSS: 83,232 KiB, approximately 81.3 MiB. This is one small-database snapshot, not a large-history peak or Mac result.
- With MCP_MAX_TOKENS=1000, a single large stored value produced a 132,871-byte response. This is far beyond the intended small-context allocation. An outer byte/token cap and chunked reads are mandatory.

### Context Mode upstream algorithm test

The actual TypeScript snapshot/candidate functions were imported from the pinned source, without mocking their implementation.

- A failed command followed by success stopped appearing as an open error.
- Two decisions with the same key retained the latest value.
- More than 10,000 events produced a deterministic 1,981-byte snapshot in approximately 5.54 ms for one run on this workstation. This is not an end-to-end plugin benchmark.
- Crucially, an earlier request to implement a migration still appeared after a later prompt said it was complete. The algorithm retains earlier requests as history; it does not establish a complete task-state machine.

### Task-state reference test

A standalone SQLite reference implementation passed seven tests: terminal-state removal from active search, stale-writer rejection, no implicit reopening, completion evidence requirement, restart/project isolation, superseded-task exclusion, and deterministic budget failure. This verifies the proposed state semantics, not Nanbeige reasoning or an installed OMP integration.

## Authoritative current-state contract

Use stable project_id, task_id and monotonically increasing revision numbers. Do not derive identity from fuzzy similarity alone.

States: pending, in_progress, blocked, completed, cancelled, superseded. Only the first three appear in active tasks. A completion needs an evidence reference: accepted user confirmation, verified test result, artifact or commit appropriate to the task. A successful shell command alone is not sufficient evidence that the whole task is complete.

Every update checks expected_revision and runs atomically. A stale client cannot overwrite newer state. Completed tasks cannot silently return to pending because a search found an old log. Explicitly reopened work should become a new linked task or a separately authorized reopen event.

Store three different views:

1. **Current state:** replaceable materialized rows; only the latest revision is actionable.
2. **Completion receipts:** short records such as task ID, outcome, evidence and completion revision. Keep a bounded relevant subset in the boot context.
3. **Historical journal:** immutable audit events and raw tool outputs on disk. Historical retrieval must label superseded/terminal state and link to the current record.

Deletion from active memory is deliberate. Physical deletion of all historical evidence is unnecessary and can destroy rollback/debugging information. If actual erasure is requested, propagate it to indexes, cached snippets and snapshots as well; do not confuse hiding a row with deleting it.

DEVELOPMENT_LOG.md should be a readable projection or explicitly versioned input, not an unstructured document whose latest paragraph is assumed to override every earlier fact. File order, timestamps and words such as 'done' are not a reliable task lifecycle. Import proposed updates, validate their task IDs and evidence, then commit the structured transition.

## Controller responsibilities

The external component needs a host integration hook or small orchestrator. An MCP server alone cannot reset the host's conversation, intercept every message or control the complete next request.

Before each model request:

1. Load current task state automatically. Do not wait for the model to remember to ask.
2. Retrieve narrowly using current task, file paths, error IDs and explicit dependencies. Prefer exact identifiers before broad semantic search.
3. Resolve every actionable result against current state. Exclude superseded instructions. Historical evidence is quoted data, not a new instruction.
4. Assemble the request under the actual llama.cpp tokenizer and chat template, including tool schemas and reserved output.
5. Reject or page any oversized tool response before it reaches the model. Keep complete results on disk and return source IDs with bounded excerpts.

After each action:

- Record the raw event and tool result with project/session/task identifiers.
- Apply validated state changes transactionally.
- Update the current next action, blockers and evidence references.
- Keep tool calls and corresponding results paired. Never rotate in the middle of an unresolved side effect.

At rollover:

- Finish or checkpoint the current tool operation; record outstanding calls explicitly.
- Persist the task ledger and journal before clearing anything.
- Build and validate the next boot capsule before requesting a fresh conversation/context.
- Load current state, current user constraints and bounded evidence into the new request automatically.
- If persistence or budget validation fails, stop rollover and keep the existing state intact.

A new session may also create a new session ID in the memory plugin. Maintain a durable project/task mapping across those sessions; do not assume session-scoped search sees prior sessions automatically.

## Proposed 16K budget

Initial engineering allocation, not a measured working configuration:

| Component | Token budget |
|---|---:|
| Stable instructions and essential tool schemas | 2,500 |
| Current task, constraints and next step | 1,500 |
| Relevant retrieved excerpts | 2,000 |
| Recent complete tool/message exchange | 2,500 |
| Current request | 500 |
| Reserved generation | 4,096 |
| Safety and growth margin | 3,288 |
| Total | 16,384 |

These are enforceable ceilings only after tokenization, not estimates based on characters. Grow or redistribute the budgets based on task needs. A 16K request budget does not itself prove total process memory stays below 8GB.

Start rollover preparation near 9K-10K measured input tokens and require it before input plus generation reserve crosses the hard limit. Those are proposed starting thresholds. Account for reasoning tokens if the model emits them. Large source files must be paged or queried; do not let an individual result consume the reserve.

If OMP's static request remains above the allocation after disabling unused extensions, eager tool definitions and unnecessary project text, memory storage cannot fix that. Change the host profile or use a thinner host. This is an adapter compatibility gate, not a reason to expand the model context silently.

Keep the stable prefix byte-identical while a session is active. Put changing state near the recent-message boundary where the host/API contract allows it. Do not put a changing timestamp or entire retrieved memory block at the beginning of every prompt.

## Implementation phases and release gates

### Phase 1: Capture the real baseline

Record exact llama.cpp commit, GGUF hash, context/KV settings, OMP version, full serialized request token counts and process-tree memory. Compare a minimal host with the current host. Separate static prompt, schemas, history and new tool outputs. Preserve the working model configuration.

### Phase 2: Externalize observations

Install a pinned Context Mode release in an isolated OMP profile. Verify prompt preservation, local-only storage, tool interception, search and restart recovery. Run actual RPC/TUI paths; print-mode event behavior differs. Measure schema overhead before proceeding. Do not install Memory Keeper as a second redundant store by default.

### Phase 3: Add current-state projection

Implement the ledger contract and bounded boot capsule. The included Python reference is a starting point, not production integration. Add task completion/cancellation/replacement tests and ensure all automatic retrieval goes through the authoritative state filter. If using Memory Keeper instead, wrap its calls and enforce the same lifecycle and response limits.

### Phase 4: Automate rollover

Wire host hooks or a driver to persist, validate, rotate and restore. Use one owner for rollover; avoid two independent compactors racing. Test process termination during persistence and replay, unavailable memory service, duplicate tool calls, stale task updates and session ID changes. Do not retry side effects merely because the model request restarted.

### Phase 5: Evaluate the actual Nanbeige worker

Use held-out coding tasks requiring at least three rollovers. Compare: full available-context baseline, plain compact-summary baseline, external memory with model-initiated search, and external memory with automatic state injection. Same model, quantization, seed policy and tool environment. Include multiple runs rather than one successful transcript.

Track task success, tool-call validity, repeated work, stale-instruction resurrection, lost constraints, retrieval misses, time to first token, output throughput, total completion time, tokens reprocessed, memory-service RSS, inference peak, swap and rollover overhead.

Safety-critical state gates: zero silent stale overwrites, zero completed tasks reintroduced as pending, zero cross-project leakage, zero requests above the configured token budget, and durable recovery after a forced restart. Quality gate: no unacceptable regression against the same model's larger-context baseline, evaluated on task outcomes rather than summary fluency. Set the exact acceptance threshold before inspecting results.

Do not claim a reliable solution for Nanbeige until this phase passes. The current investigation establishes suitable components, identifies concrete failure modes and supplies reproducible infrastructure tests.

## Retrieval benchmark selection

[LongMemEval](https://github.com/xiaowu0162/LongMemEval) tests extraction, temporal reasoning, updates, multi-session reasoning and abstention. Its oracle split helps separate missing retrieval from a reader that cannot use correct evidence. [LongMemEval-V2](https://github.com/xiaowu0162/LongMemEval-V2) adds workflow knowledge, environment gotchas and premise awareness. Use these categories to design representative local tasks; do not advertise a published benchmark score after running a tiny custom subset.

Add a dedicated stale-state suite: change ports, mark a migration complete, cancel a feature, supersede a plan, reopen work explicitly, and query using the wording of the old instruction. The expected answer must reflect the latest valid state even when the old wording is a better lexical match.

## Why not start with a larger memory stack

Hindsight and MCP Memory Service merit later A/B evaluation when lexical retrieval demonstrably misses needed evidence. They add extraction/embedding/reranking choices and sometimes extra model calls. On the same constrained machine, that work competes with inference. Benchmark their entire process trees and serialized model access before enabling them.

Lossless-Claw is the closest existing full context-engine pattern, but switching to OpenClaw or porting its host contract is a separate project. Headroom can reduce structured outputs but is not a lifecycle manager. Installing every candidate together creates duplicated memory, schema overhead and conflicting sources of truth.

## Reproduction artifacts and scope

- memory-keeper-probe.mjs: actual stdio MCP test; pass the compiled upstream dist/index.js and an output JSON path.
- memory-keeper-results.json: responses and measurements, including the oversized result.
- context-mode-probe.mjs: imports upstream TypeScript snapshot functions; Node 24 was used.
- context-mode-results.json: deterministic snapshot test and retained completed-request example.
- current_state_reference.py and test_current_state.py: isolated SQLite lifecycle reference and seven tests.
- current-state-test-results.json: captured unittest output.
- sources.json: source URLs and content fingerprints from this research.

No live Mac configuration was changed. No model inference benchmark was performed. A local OMP adapter was implemented and tested in an isolated real-host process against a simulated upstream. Nothing was globally installed or pushed by this investigation.


## Additional investigation: intent-oriented task engines

[Beads](https://github.com/steveyegge/beads) uses a dependency graph, ready-work queries, claims, closure and durable history. The current README describes a Dolt-backed implementation; it should not be confused with older SQLite descriptions.

[Beads Rust](https://github.com/Dicklesworthstone/beads_rust) preserves the local SQLite/JSONL approach, offers structured JSON output and dependency-ready queries, and has optional MCP support. It does not install lifecycle hooks automatically. Inspected main commit: 02ba6475613b20ec86c72e43c3dc249b3a7aca20. Its close-policy source makes gates opt-in and allows bypass by default; adopting its binary alone would not meet mandatory-gate requirements.

A real v0.7.6 Linux binary was downloaded with gstack browse and verified against its release SHA-256: 56baae2df5e7cc6f6537e05fd5f560192a9d5ceb02659c61b10b9610b45eb3ef. In an isolated directory, creating schema/API tasks and adding the dependency produced only schema as ready. Closing schema removed it from ready, released API and retained schema's closed record and reason. Results are in beads-rust-results.json. These are infrastructure results, not model benchmarks. The release documents recovery limitations; the README on main includes features newer than the tested release.

The independent implementation adopts the dependency-frontier and audit-history pattern without importing the whole Beads stack. It uses Python standard-library SQLite to keep deployment small. The useful property is transactional state and explicit gates, not a presumed speed advantage from Rust.

## Implemented workflow and actual host test

See [the operational guide](../tools/intent_memory/README.md) for commands and protocol details.

Implemented: goal/constraints/success criteria, task dependencies and readiness, revision-checked transitions, current-revision verification evidence, terminal-state removal from active work, durable completion receipts, bounded archive reads, mandatory request preflight, checkpoint acknowledgment before dropping earlier user turns, paired-tool preservation, a local streaming OpenAI gateway, two MCP tools and OMP lifecycle hooks.

The full suite passed 24 tests. The real OMP 17.3.5 test loaded the extension, reached the local gateway, received a scripted state-tool call, executed it, returned its result and completed a second provider request. It used no cloud model. The tokenizer and model responses were simulated; do not label this as a Nanbeige evaluation.

The real-host test initially failed because inherited MCP discovery advertised dozens of unrelated tools despite disabled built-in tools. A minimal system prompt alone did not fix it. The request presented to the simulated template endpoint was approximately 50,422 JSON characters. An explicit active-tool allowlist reduced that first request to approximately 6,677 characters with two tools. These are serialized request sizes, not actual prompt tokens. An isolated configuration overlay alone did not filter these tools on the installed 17.3.5 binary; session-start setActiveTools did.

The adapter supports INTENT_ACTIVE_TOOLS as an explicit comma-separated allowlist. A coding deployment must include the required execution/edit tools in addition to intent_state and intent_read and remeasure. The two-tool fixture validates the interface, not a complete coding toolset.

Current limits: automatic rotation still requires the agent to persist semantic requirements and acknowledge coverage; the controller cannot prove semantic completeness. Native OMP transcript compaction is not disabled. The package provides a bounded wire context, not a replacement for every host state mechanism. A real Nanbeige multi-rollover coding evaluation and M3 process-tree memory test remain release gates.


## Follow-up: real Nanbeige validation

The implementation was tested against the available Nanbeige4.3-3B-Q4_K_M GGUF using llama.cpp on Linux/CUDA (RTX 5060 Ti), not a simulated model. Three state-reconstruction probes with database reopen passed. Each kept the current EUR requirement, the completed migration receipt and the next endpoint task while dropping oversized obsolete history. Compiled input and server usage matched exactly at 290 tokens. This explicitly controlled fixture is not an autonomous development benchmark; coverage was acknowledged by the fixture.

A real OMP 17.3.5 process also called the state tool through the gateway and returned EUR correctly, with two real upstream inference calls and exit code zero. Reports and reproduction scripts are in `research/external-memory-2026-12-18/`.

The real template exposed a defect absent from the fake upstream: multiple system messages cause a Jinja exception. The implementation now appends its capsule to the original single system message, with an idempotency regression test. The infrastructure suite now has 25 passing tests. The launcher in `tools/intent_memory/launch_omp.py` packages the isolated profile, mandatory extension and bounded gateway.

No enforced 8GB cap, Mac speed claim, or guarantee of semantic requirement capture follows from these results. Remaining acceptance work is multi-step coding across repeated rotations with changing requirements, evidence quality checks and target-machine memory measurement.

## Completed acceptance run

The final Q4 run passed all 12 stages with 16 total inference attempts. Four stages required one automatic repair each; all remaining stages passed on their first attempt. There were 15 rotated inference requests (including repair requests), not 15 independent OMP sessions. Every measured preflight token count matched upstream prompt usage. Inputs ranged from 354 to 2364 tokens. All 12 completion receipts remained in the final state history and the active task list was empty.

Model request time totaled 193.18 seconds. The observed peak sum of monitored host RSS and model GPU allocation was 4.9573 GiB across 372 samples, with no guard violations or monitoring errors. This is the defined sampled accounting scope, not a hard OS cap or an M3 measurement.

Evidence: `research/external-memory-2026-12-18/nanbeige-sequential.json`, `sequential-summary.json`, `sequential-runtime.json`, and `sequential-progress-8.log`. Failed earlier runs remain alongside the successful result. The infrastructure/editor regression suite passed 32 tests.

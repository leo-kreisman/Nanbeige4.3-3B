# Intent Memory: Local 16K Workflow Controller

Status: experimental implementation with 32 infrastructure tests, real OMP/model integration, three state probes and a passing 12-phase controlled coding sequence on Linux/CUDA. No M3 or autonomous coding success claim is made. This package is independent of Claude, MLX, Context Mode and Memory Keeper.

## Purpose and runtime

Keep a future-oriented working context: objective, constraints, acceptance criteria, active tasks, blockers, dependency-ready work and next actions. Completed/cancelled/superseded tasks leave the active list. Their events, verification artifacts and receipts remain on disk.

Runtime: Python 3.10+ standard library and SQLite WAL. No embedding server or second LLM. Node 24 is needed only for the adapter-contract test. Use one database per project. Rust remains a possible packaging alternative; database invariants, rather than implementation language, provide determinism.

## Components

- engine.py: transactional state, revisions, evidence gates, archive, tokenizer and context compiler.
- main.py: CLI, two-tool stdio MCP server and serial local OpenAI gateway.
- omp-extension.ts: lifecycle hooks and two state tools for OMP OpenAI-chat providers.
- test_engine.py: state/context invariants.
- test_transport.py: real HTTP/MCP transports with a simulated upstream.
- test_omp_adapter.mjs: mocked OMP contract against the real gateway, not a real OMP binary test.

## Complete workflow

1. Register objective, persistent constraints and success criteria.
2. Create tasks with stable IDs, acceptance criteria and dependencies. Dependencies must already exist, preventing forward-reference cycles.
3. Claim a ready task with its current revision and a concrete next action.
4. Before inference, archive the request, load authoritative state, externalize large tool results, and count the actual formatted prompt.
5. Before dropping earlier user turns, persist their still-valid requirements in goal/tasks and acknowledge checkpoint coverage. Missing coverage refuses rotation.
6. Retain the complete current user/tool loop, preserve static instructions and inject the current state. Never split an unresolved tool-call/result pair.
7. Execute explicit verification commands, save full logs on disk, and record their hashes and exit status. Every criterion needs passing evidence at the current task revision.
8. Complete the task transactionally. It disappears from active work, stays in history, and releases dependent tasks. A later failing check overrides an earlier pass for the same criterion/revision.
9. The stop hook refuses successful completion while active tasks remain. Operator interruption is still possible.

The controller rotates the wire context. It does not delete OMP's transcript or invoke a new-session command. OMP can retain the complete session while the model sees a bounded request. Coordinate OMP's own compactor separately; the gateway does not change the host's internal usage accounting.

## Initialize an isolated project

Run from the repository root. Replace the example objective, paths and checks with real ones.

    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action goal --json '{"objective":"Implement the service","constraints":["Preserve public API"],"success":["Regression tests pass"]}'
    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action create --json '{"key":"schema","title":"Implement schema","criteria":["schema-tests"]}'
    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action create --json '{"key":"api","title":"Implement API","criteria":["api-tests"],"deps":["schema"]}'
    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action transition --json '{"key":"schema","revision":1,"status":"in_progress","next_action":"Implement schema and run regression tests"}'

Start the existing GGUF llama-server separately with a 16,384 context limit and one slot/request. Initially preserve its working model/KV settings. Then:

    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db serve --upstream http://127.0.0.1:8080 --port 8098 --context 16384 --reserve 4096 --input-target 10000

Configure the agent's OpenAI-compatible endpoint as http://127.0.0.1:8098/v1, preserving the model ID. The gateway forwards /v1/models. It binds only to loopback and serializes requests.

Supported: OpenAI chat-completions with text messages, tools and streaming. Not implemented: Anthropic Messages, OpenAI Responses, multimodal input, concurrent agents, LAN authentication or upstream API-key configuration. Keep the service local.

The upstream must support /apply-template and /tokenize. Tool definitions must appear in the rendered template. Missing endpoints, missing tools, an oversized static prompt or an oversized current turn cause refusal. There is no heuristic token-count fallback. Validate the preflight count against upstream prompt usage before production: special-token/template flags differ across builds.

Set the client's maximum generation to at most 4,096 tokens, including generated reasoning. A configured 16K window does not establish an 8GB process-tree memory bound.

## Required OMP hooks

Load omp-extension.ts using the installed OMP release's extension/plugin loader and set INTENT_MEMORY_URL=http://127.0.0.1:8098. Keep inference routed through the gateway too, so an extension error cannot bypass wire budgeting.

- session_start: require the state service.
- before_provider_request: prepare/validate the payload; return the replacement directly as OMP requires.
- tool_result: archive tool-result events.
- agent_end: archive the final active transcript snapshot.
- session_stop: block completion if active tasks remain or state is unavailable.

The extension registers intent_state and intent_read. Do not also register duplicate standalone MCP tools in this OMP profile. Other hosts can use MCP but need an equivalent stop hook and gateway routing.

The adapter was loaded into OMP 17.3.5 in an isolated local test with a simulated upstream. A real state-tool call/response roundtrip passed. The user's Mac has not been tested. Later real-model integration results are documented below. OMP subagents have different stop behavior and are outside this initial single-agent scope.

## Standalone MCP

    python3 /path/to/Nanbeige4.3-3B/tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db mcp

Only two tools are advertised. intent_read pages are at most 512 characters; serialized tool results over 4,096 bytes become source pointers. CLI output is for operators and is not the bounded MCP path.

## Verification, completion and checkpoint

    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action verify --json '{"key":"schema","criterion":"schema-tests","argv":["python3","-m","unittest","tests.test_schema"],"cwd":"/path/to/project","timeout":120}'
    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action transition --json '{"key":"schema","revision":2,"status":"completed"}'
    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action checkpoint
    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action state
    python3 tools/intent_memory/main.py --db /path/to/project/.intent-memory/state.db action history --json '{"key":"schema"}'

Checkpoint acknowledges prior user-request coverage against the current structured state. A changed state or covered history invalidates it. The agent should checkpoint proactively. If it reaches the ceiling without coverage, persist missing requirements through the CLI, checkpoint and retry. No second model is launched automatically to repair missing semantic state.

An exit-zero command is evidence that this command passed, not proof it was a meaningful test. Configure real acceptance checks and protect them if needed. Deterministic transitions cannot infer semantic truth from arbitrary prose. The controller checks acknowledgment/revisions, not whether the model represented every implication correctly.

## Operational limits and acceptance

- Account for inference, gateway, host and optional services within the 8GB allowance. No target-machine measurement is included.
- A static 22K prompt cannot fit a 16K budget. Thin startup instructions/tool schemas first; the gateway refuses instead of truncating them.
- Changing state can invalidate part of the cached prefix. Static prefix order is retained; measure cache reuse.
- Verification executes with local user permissions and without shell interpolation. It is a trusted-agent execution interface, not a sandbox. Do not expose this unauthenticated loopback service to a LAN.
- Long verification can exceed the adapter's 60-second HTTP timeout; use the CLI for long checks or coordinate timeouts.
- Client disconnects preserve response bytes read so far, not necessarily the full upstream result.
- Back up SQLite using its backup facility and retain the artifacts directory. Do not remove WAL files during writes.
- Revisited terminal work requires a new task. Full history is available by task ID; historical instructions never automatically reopen work.

Run:

    python3 -m unittest discover -s tools/intent_memory -p 'test_*.py' -v

Current tests cover state, dependencies, evidence revisions, restart, bounded retrieval, paired tools, rollover, tokenizer transport, streaming, MCP and mocked OMP hooks. Their upstream/tokenizer is simulated. Later sections record real-model probes and controlled sequential acceptance. Remaining gate: autonomous long OMP coding sessions and target-machine whole-process memory validation. See ../../docs/EXTERNAL-MEMORY-16K-RESEARCH.md.


## Verified host profile and discovery pitfall

Real OMP 17.3.5 imported unrelated MCP schemas even with --no-tools. Disabling built-in tools is not equivalent to disabling MCP discovery. The adapter supports an explicit allowlist:

    export INTENT_ACTIVE_TOOLS=intent_state,intent_read,bash,read,edit,write
    export INTENT_MEMORY_URL=http://127.0.0.1:8098
    omp --no-extensions -e /path/to/tools/intent_memory/omp-extension.ts --model your-local-provider/your-model

Use actual tool IDs exposed by the installed OMP version; do not assume every name above exists. --no-extensions retains explicitly supplied -e paths in the tested CLI. Configure the provider base URL to the gateway. For a deliberately minimal prompt, --system-prompt accepts replacement instructions; preserve required coding constraints explicitly rather than deleting them blindly.

The successful fixture allowed only intent_state,intent_read and used a short explicit system prompt. First serialized template-request size fell from about 50,422 to 6,677 JSON characters. A real coding profile will be larger. The test file records tool names and request sizes without using real credentials or inference.


## Isolated OMP launcher

Start the existing GGUF llama-server first. The launcher does not change its weights, quantization, GPU settings or context allocation. It creates a project-local `.intent-memory` directory; exclude that directory from version control because it contains transcripts and command output.

    python3 tools/intent_memory/launch_omp.py --project /path/to/workspace --upstream http://127.0.0.1:8080 --model YOUR_SERVER_MODEL_ID --objective "Implement the invoice service with tested EUR accounting"

On subsequent runs omit `--objective`: existing intent is preserved. The launcher starts and stops only its gateway, generates an isolated provider profile, loads the mandatory adapter, and limits active tools to read/write/edit/bash/intent_state/intent_read. No embedding daemon is needed. The upstream model server remains under operator control. Launcher syntax and help were checked; the equivalent provider/adapter path is covered by the real OMP tests. Full interactive launcher behavior remains a separate acceptance check.

## Real Nanbeige validation

Run the opt-in probe against a real llama.cpp server:

    python3 tools/intent_memory/benchmark_live.py --upstream http://127.0.0.1:8080 --output /path/to/live-results.json

The December 18 run used Nanbeige4.3-3B-Q4_K_M on Linux with an RTX 5060 Ti. Three reconstructions, each with a database reopen, passed: EUR superseded USD, migration remained completed, and endpoint remained next. The compiled input was 290 tokens and the real server reported exactly 290 prompt tokens. Later requests reused 289 cached tokens. This is a deliberately small state-reconstruction test, not three autonomous development tasks. The fixture explicitly registers requirements and acknowledges coverage. It does not prove the model can extract every requirement from arbitrary user prose.

The real template rejected multiple system messages. The compiler now appends its state capsule to a single original system message and strips only its own suffix during repeated preparation; a regression test covers idempotency. Multiple independent system/developer prefixes retain their original roles and can still require a model-specific adapter.

Results: `research/external-memory-2026-12-18/nanbeige-live-continuity.json`. The short 33-token replies are unsuitable for a sustained throughput claim. This run was not under an enforced 8GB process-tree cap and does not predict M3 speed.

The real OMP 17.3.5 + Nanbeige Q4 + gateway read-only tool roundtrip also passed (exit 0, two upstream completions). Reproduce with `research/external-memory-2026-12-18/probe_nanbeige_omp.py` while a test server listens on localhost:18080 and port 18098 is free. The script uses an isolated temporary OMP profile and cleans up its gateway. This validates transport and one actual tool call; it does not establish multi-task coding reliability.

## Sequential coding acceptance completed

See `docs/INTENT-MEMORY-SEQUENTIAL-ACCEPTANCE.md` for the complete 12-stage real Nanbeige Q4 run. All 12 stages passed with automatic repair, requirement replacement, cumulative regression checks and repeated database reopen. The harness owns registration and coverage; this is not a claim of fully autonomous OMP project completion.

For the tested backend, explicitly setting `--cache-ram 0` prevented the additional prompt RAM cache from consuming the budget across runs. `--reasoning-budget 1024` reserved room for final code during repair. These are server startup options; the gateway cannot retroactively impose them on an existing server. Confirm support with the installed server help before using them. Runtime details and sampled memory accounting are recorded in the acceptance guide.

# Market memory tools: measured correction to the custom-controller approach

Research and tests: 2026-12-23. All results below are Linux workstation measurements, not M3 measurements. No model throughput, semantic retrieval quality, or autonomous coding benchmark was run in this audit.

## Decision

Prefer existing products as the state engines. Beads 1.4.2 (MIT) is the strongest tested match for authoritative objectives, dependencies, active tasks and completed history. Mnemopi 19.8.2 (MIT) is a promising complementary local SQLite memory engine with an existing OMP wrapper. It is independently installable; it is not a new database implemented by this repository.

The previous repository-specific intent-memory controller remains an experimental implementation and its earlier controlled tests remain historical evidence. Those tests do not make it a mature third-party product. This audit does not silently migrate or delete its records. A production migration and full OMP/model rotation validation remain pending.

## Actual tests

| Product | License and backend | Measured outcome | Important limit |
|---|---|---|---|
| Beads 1.4.2 | MIT; embedded Dolt | Five workflow checks passed: dependencies, completion, next ready task, persisted completed record, current requirement and history access | No native OMP setup recipe was listed; automatic evidence gates and context rotation are not supplied by these CLI tests |
| Memory Keeper source 0.14.1 | MIT; SQLite | Update, checkpoint/restart and recovery worked; eight-tool minimal profile | A configured 1,000-token setting still allowed a 132,871-byte response in this probe |
| MCP Memory Service 14.0.0 | Apache-2.0; SQLite | Current-value update, active/completed filtering and server restart persistence passed | One result could return 132,702 bytes; result count is not a token budget |
| Mnemopi 19.8.2 | MIT; SQLite | Updated requirement, database reopen, forget and separate-database isolation passed | Same database with different bank names did not isolate the fixture using the tested default facade settings |
| Context Mode | Elastic License 2.0 | Source/license reviewed; existing OMP integration noted | Does not satisfy a plain MIT/Apache requirement |
| Beads Rust | MIT text plus additional restrictive rider | License reviewed | Do not describe it as an unqualified MIT alternative |

Memory Keeper peak RSS was about 79 MiB. Memory Service server RSS was about 125 MiB. Beads maximum child RSS was about 184 MiB in the small CLI fixture. The initial Mnemopi probe peaked around 120 MiB. These different measurement scopes are not an apples-to-apples memory benchmark and exclude the model server, agent and operating system.

Beads default prime output measured 5,915 bytes. This is not a tokenizer count. Its optional PRIME.md override can keep startup instructions smaller, but no whole-request token limit was verified here.

Mnemopi stored a complete 136,313-byte serialized record and returned a 1,303-byte recall result. Its public RecallOptions documents a default 500-character content preview and a contentPreviewChars option. Full content remains accessible through get. This is a per-result preview, not a guarantee that the total agent request stays below 16K tokens. Retrieval metadata, result count, tool schemas and other messages still consume context. A separate SQLite file per project passed the isolation fixture; different bank labels alone did not. Do not claim bank isolation without testing the chosen OMP wrapper settings.

The Memory Service run used hash embeddings without ONNX or a remote LLM. It validates storage/API behavior, not semantic search quality. Mnemopi ran FTS-only without embeddings or a remote LLM.

## Intended workflow using existing engines

1. Store authoritative tasks, dependencies, status and completion reason in Beads. Completed records remain history; they disappear from the ready queue. Use upstream commands rather than a second custom task database.
2. Store explanatory notes and searchable artifacts in Mnemopi. Use one database per project until the exact bank-scoping configuration passes integration tests. Keep concise current facts separate from lengthy historical artifacts.
3. At session start, obtain only the current objective, the selected ready/in-progress task, its acceptance criteria, constraints and short completion references. Do not inject all records or the full default tool catalog.
4. Before task closure, run the project's real tests and attach their evidence/references. Beads can record closure, but this audit did not implement or validate an unbypassable test gate.
5. On a requirement change, update the authoritative task and the current fact. Preserve the reason and completed evidence. Do not let a retrieved historical note silently reopen completed work.
6. Before context exhaustion, persist current status, unresolved work and references; create a fresh model session and inject the small current-state view. Use the target server's tokenizer to budget the fully rendered request, reserving output and tool-result space.
7. Keep tool output previews bounded. Fetch long artifacts in explicit chunks only when necessary. Do not confuse a retrieval limit of one item with a token limit.

Steps involving session hooks and rotation require validation against the exact OMP version. Mnemopi already has an OMP wrapper; Beads does not list an OMP-specific setup recipe. Any glue should call these products and enforce delivery limits, not reimplement their persistence. This document is not a claim that those hooks are already installed or that the old custom controller has been replaced.

## Reproduce the probes

Use an isolated directory and preserve these scripts/results. Beads is installed on this workstation at ~/.local/bin/bd. The verified Linux amd64 archive was beads_1.4.2_linux_amd64.tar.gz with SHA256 14b7d8edd3c45a1799f45bdfdfcf1a57dd85a83ec05432d9bcc8f4eb434d676b. Select the matching official asset for another architecture; do not run the Linux binary on macOS.

Run test_beads.py with Python 3 and BD_BIN pointing to the upstream bd binary. RESULT_PATH selects a new report. It creates an isolated temporary Git workspace and disables agent-file generation and hooks. The fixture deliberately does not alter your production repository.

For Memory Service, install mcp-memory-service==14.0.0 in an isolated virtual environment. Start its HTTP server on loopback with an isolated MCP_MEMORY_BASE_DIR and MCP_MEMORY_SQLITE_PATH, MCP_MDNS_ENABLED=false and MCP_ALLOW_ANONYMOUS_ACCESS=true. The latter is only appropriate for this loopback test. Run memory server --http --http-host 127.0.0.1 --http-port 18987, then test_memory_service.py. MEMORY_SERVICE_URL and RESULT_PATH are configurable. Restart the server with the same database and fetch the history_hash from the report to reproduce the separately verified restart check. The script itself does not restart a server. Stop the test server afterwards.

For Mnemopi, use Bun 1.4.4 or a compatible version. This directory's package.json and bun.lock pin the tested package and resolved dependencies. Run bun install --frozen-lockfile, then bun test_mnemopi.ts with RESULT_PATH pointing to a new output file. The test uses temporary SQLite databases, no embeddings and no model API. The package installer reported 19.8.12 available; this audit deliberately tested 19.8.2 to match the inspected source checkout. It must not be called the newest version.

The Memory Keeper probe is in ../external-memory-2026-12-18/memory-keeper-probe.mjs; this audit's JSON records the rerun. The tested source checkout was 4f33fb6e79fb787e555d06feb91c2c5a3de26df3. Install its documented dependencies before running the probe and use an isolated data directory.

## Failures and corrections

- The first Beads test incorrectly searched for a closed ID anywhere in the ready-list JSON. The next task legitimately included that ID in dependency metadata. The assertion was corrected to compare top-level task IDs; the initial failed harness result is preserved.
- Memory Keeper and Memory Service passed storage checks but failed the large-response size gate. Neither should be connected to a small-context agent with an unrestricted response path.
- Mnemopi same-file bank isolation did not satisfy the test. A separate database per project did. The initial result remains in mnemopi-initial-bank-check.json; no blanket claim about all wrapper scoping is made.
- Bun 1.3.11 was below the package's declared minimum. Bun 1.4.4 was downloaded and verified in a temporary directory without upgrading the global installation.

## Workstation slowness diagnosis

The workstation had about 31 GiB available RAM during sampling. Swap occupancy was high (about 17 GiB), but sampled swap-in/out were zero and memory-pressure averages were zero. Occupied swap is not proof of current thrashing. The two GPUs were 16 GiB each, not a single 32 GiB allocation; neither was saturated. Existing unrelated model servers were left running.

A Git process launched by the desktop app was using approximately one CPU core while reading multi-gigabyte model chunks from results/edge0-35b-github-mirror/assets and writing a temporary pack. This was a concrete source of CPU and disk load, although it does not prove the sole cause of UI latency or fan noise. The main renderer used roughly 2–3 GiB RSS, not the machine's entire RAM.

The Git process priority was lowered to nice 15. After verifying no tracked files existed under that cache directory, the directory was added to the local .git/info/exclude in JEV_experiment. This local exclusion is intentionally not a global ignore rule or a deletion of model files. The already-running Git process subsequently exited. It is not proven that the priority change caused completion. A later snapshot still showed about 31 GiB RAM available. End-to-end Codex interaction latency was not benchmarked.

## Primary sources

- Beads code, MIT license, releases and setup recipes: https://github.com/gastownhall/beads
- Beads tested release: https://github.com/gastownhall/beads/releases/tag/v1.4.2
- Mnemopi source and documentation: https://github.com/can1357/oh-my-pi/tree/main/packages/mnemopi
- OMP source inspected at revision 228372bd482b4e2fbcb127155fd364c497c9a782
- Memory Keeper: https://github.com/mkreyman/mcp-memory-keeper
- MCP Memory Service: https://github.com/doobidoo/mcp-memory-service
- Context Mode license: https://github.com/mksglu/context-mode/blob/main/LICENSE
- Beads Rust license: https://github.com/Dicklesworthstone/beads_rust/blob/main/LICENSE

## Acceptance gates still required

A real OMP + local model task must survive several fresh sessions, updated requirements, completed dependencies and failure/retry cycles. Measure rendered prompt tokens, task correctness, total process-plus-GPU memory and response sizes. Validate hook failure behavior and migration/rollback before making this the production default. Small fixture success is necessary evidence, not a substitute for those tests.

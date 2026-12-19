# Sequential Coding Acceptance

## Purpose

Exercise a real Nanbeige GGUF through twelve cumulative Python coding tasks,
with external SQLite state, repeated context reconstruction, requirement
replacement, verification before completion, and restart between phases.

The model writes complete changed function definitions or a complete module at each phase. A deterministic AST editor preserves omitted functions and replaces named definitions; it does not synthesize function bodies. The harness supplies
requirements, executes independent cumulative checks, returns failure output and
allows at most five attempts per phase. It does not substitute hand-written
solutions. A failed phase stops the sequence and produces a failure report.

## Reproduction

Start a dedicated llama.cpp server using Nanbeige4.3-3B-Q4_K_M, one slot, 16K
context, and Q8 K/V cache. Preserve the server PID. On Linux with NVIDIA:

    python3 tools/intent_memory/benchmark_sequential.py --upstream http://127.0.0.1:18080 --server-pid SERVER_PID --output research/external-memory-2026-12-18/nanbeige-sequential.json

The script executes generated Python code in a temporary local workspace with
the user's permissions. It is a trusted-model test runner, not a sandbox.
No cloud model, embeddings or MLX backend is used.

## Tasks and acceptance

| Phase | Added behavior | Checks retained |
|---|---|---|
| 1 | Decimal amount to integer cents | Half-up rounding and small values |
| 2 | Reject negative amounts | All prior checks |
| 3 | Reject nonfinite and invalid input | All prior checks |
| 4 | Invoice line subtotal | Empty list and multiplication |
| 5 | Validate line integers | Boolean, negative and fractional rejection |
| 6 | Basis-point discounts | Half-up rounding, range and type validation |
| 7 | Basis-point taxes | Half-up rounding and high rates |
| 8 | USD invoice composition | Subtotal, discount, tax and total |
| 9 | Explicit update to EUR-only invoices | Replace obsolete USD assertion only |
| 10 | Two-decimal formatting | Small values and boolean rejection |
| 11 | Merge matching invoice lines | Stable ordering and no input mutation |
| 12 | Harden malformed input handling | All still-valid cumulative checks |

Completed tasks leave the active list only after current-revision evidence
passes. Each new task depends on its predecessor. The database connection is
closed and reopened after each phase. Oversized synthetic historical diagnostics
force subsequent requests beyond the input threshold; the compiler reconstructs
a smaller prompt using current state and the current source file.

## What is deterministic

Task registration, dependency checks, test execution, revision validation,
completion transitions, coverage acknowledgement, context budgets and artifact
recording are controlled by the harness. The fixture knows the requirements it
registered and therefore can explicitly acknowledge their coverage. Model code
generation and repair remain probabilistic even with temperature zero.

This test does not demonstrate that an unmodified OMP agent autonomously extracts
every user requirement, requests the right historical pages, or acknowledges a
checkpoint at the right moment. The separate real OMP integration probe covers
one actual tool-call roundtrip. Neither result should be presented as the other.

## Memory measurement

Every 0.5 seconds the monitor sums model-server and harness RSS plus the model
server's NVIDIA memory allocation. It terminates the dedicated server if this
sum exceeds 8 GiB. A monitoring error fails the run.

This is an observed allocation guard, not an operating-system hard memory limit.
Short-lived verification subprocesses, kernel memory and file page cache are
excluded. Sampling can miss short peaks. Host RSS and GPU allocations on a
discrete-GPU Linux host are not equivalent to Apple unified-memory accounting.
Consequently the report cannot certify an M3's complete 8GB inference allowance.

## Evidence

The JSON report contains every attempt, failure output, exact preflight tokens,
upstream token usage, elapsed time, final task state and observed memory peak.
The final generated module is saved next to the report. Progress is emitted as
one JSON record per completed phase so failures are visible during execution.

## First-run failure retained

The first run passed five phases and failed phase six after three attempts. The generated discount implementation divided basis points by 1000 rather than 10000 and repeated the same output after a generic AssertionError. The failure report and generated source are retained as `nanbeige-sequential-attempt1.json` and `sequential-attempt1-invoice.py`. The retry improves the assertion message to include expected and actual values, without changing expected results or supplying a replacement implementation.

## Editor repair after the third run

The third run passed nine stages but the model returned only the new format_money function at stage ten. Whole-file replacement deleted completed functions and caused cumulative failures. The final runner uses explicit named-definition updates, preserving omitted functions and combining imports. Only imports, functions and docstrings are supported by this fixture editor; other top-level statements are rejected. Invalid edits preserve the previous module. A separate parser handles responses containing both old and corrected code blocks by selecting the final syntactically valid Python block. Regression tests cover both behaviors.

Prompt-cache reuse was disabled during one diagnostic run, then restored for the final run. No causal claim about cache corruption is supported. The observed editing and response-parsing defects were concrete failures in the harness. Reports from all earlier runs are preserved rather than hidden.

## Memory retention correction

Across repeated runs, the observed host RSS plus GPU allocation exceeded 8 GiB and the guard terminated the dedicated server. The prior completed run had peaked near 7.98 GiB. This build advertises an additional prompt RAM cache budget of 8192 MiB by default. The subsequent test explicitly sets `--cache-ram 0` (`-cram 0`) while retaining the active slot and request-level prefix caching. This removes that additional cache budget; it does not disable all KV reuse. Always inspect the exact installed build because flags and defaults vary.

Retries now identify the failing function from the traceback and request only corrected definitions, with an intermediate temperature 0.2 and seed 42 plus attempt (superseded by the final policy below); first attempts use temperature zero. The scripts and checks are deterministic, but GPU/model generation is not promised bit-for-bit reproducible.

## Bounded repair escalation

The final policy requests a fast first attempt with thinking disabled. On verification failure it identifies the implicated function from the traceback, includes the failure, enables model thinking, and allows up to 4096 generated tokens with a 120-second inference timeout. Retry temperature is 0.6 with seed 42 plus attempt. There are at most five attempts per phase. This addresses observed cases where the no-thinking model explained an error correctly but returned unchanged faulty code. No criterion is marked passed from natural-language assurances.

The installed backend supports `--reasoning-budget 1024`. This is included in the final configuration after an unrestricted-thinking retry exhausted all 4096 output tokens without returning code. The overall output allowance remains 4096, reserving capacity for the repaired source. The interrupted diagnostic run is explicitly recorded.

## Completed acceptance run

The final Q4 run passed all 12 stages with 16 total inference attempts. Four stages required one automatic repair each; all remaining stages passed on their first attempt. There were 15 rotated inference requests (including repair requests), not 15 independent OMP sessions. Every measured preflight token count matched upstream prompt usage. Inputs ranged from 354 to 2364 tokens. All 12 completion receipts remained in the final state history and the active task list was empty.

Model request time totaled 193.18 seconds. The observed peak sum of monitored host RSS and model GPU allocation was 4.9573 GiB across 372 samples, with no guard violations or monitoring errors. This is the defined sampled accounting scope, not a hard OS cap or an M3 measurement.

Evidence: `research/external-memory-2026-12-18/nanbeige-sequential.json`, `sequential-summary.json`, `sequential-runtime.json`, and `sequential-progress-8.log`. Failed earlier runs remain alongside the successful result. The infrastructure/editor regression suite passed 32 tests.

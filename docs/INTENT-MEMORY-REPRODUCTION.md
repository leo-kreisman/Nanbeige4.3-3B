# Intent Memory — Agent Reproduction Runbook

## Contract

Reproduce the published controlled workflow before enabling it for ordinary work. Use GGUF with llama.cpp. All commands below run from the repository root unless stated otherwise. Preserve the user's existing server, OMP profile and credentials. Use a separate project directory and unused loopback ports. This runbook does not require MLX or model conversion.

Read INTENT-MEMORY-SESSION-AUDIT.md first. The exact observed configuration is tools/intent_memory/runtime-lock.json. Pin the repository commit used for reproduction and record every deviation. Different hardware, compiler, backend or model quantization requires a new result report; do not copy the published performance numbers into it.

## 1. Acquire the package and prerequisites

    git clone https://github.com/leo-kreisman/Nanbeige4.3-3B.git
    cd Nanbeige4.3-3B
    git rev-parse HEAD
    python3 --version
    node --version
    omp --version

Core memory service needs Python 3.10+ with sqlite3; no pip packages. Regression tests additionally use Node and the OMP executable. The measured versions are Python 3.10.12, SQLite 3.37.2, Node 24.14.0, OMP 17.3.5 and Bun 1.3.11. Obtain OMP from https://github.com/can1357/oh-my-pi/releases/tag/v17.3.5 using its platform release asset and upstream installation instructions; add its executable to PATH and verify its version. Do not silently substitute the newer release discussed in the research audit: that audit and the tested host have different versions. If the pinned asset is unavailable, record the substitute and rerun adapter tests.

For building llama.cpp install Git, CMake and a C/C++ toolchain. CUDA builds require a compatible NVIDIA driver and CUDA toolkit; the measured toolkit was 12.8. macOS requires Xcode command-line tools and a native Apple Silicon build. Linux and macOS binaries are not interchangeable. The supplied source-tree patch is for provenance and adds an unused MoE option, not an acceleration used by this experiment.

## 2. Build a pinned backend in an isolated directory

    git clone https://github.com/ggml-org/llama.cpp.git vendor/llama-intent
    git -C vendor/llama-intent checkout 002a12ad25503a93501b2e188c360029830a241a
    git -C vendor/llama-intent apply --check ../../tools/intent_memory/provenance/backend-working-tree.patch
    git -C vendor/llama-intent apply ../../tools/intent_memory/provenance/backend-working-tree.patch

The commands reproduce the captured source-tree state. The original binary's exact build provenance was not independently established; its SHA-256 is recorded for identification only. If a clean upstream build is preferred, omit the two apply commands and record that deliberate difference.

Linux CUDA:

    cmake -S vendor/llama-intent -B build/llama-intent -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON -DGGML_CUDA_GRAPHS=ON -DGGML_NATIVE=ON -DLLAMA_BUILD_MTMD=OFF
    cmake --build build/llama-intent --config Release -j 4 --target llama-server

macOS Apple Silicon, still using GGUF and llama.cpp:

    cmake -S vendor/llama-intent -B build/llama-intent -DCMAKE_BUILD_TYPE=Release -DGGML_METAL=ON -DGGML_CUDA=OFF -DLLAMA_BUILD_MTMD=OFF
    cmake --build build/llama-intent --config Release -j 4 --target llama-server

Metal here is llama.cpp's native GPU backend, not an MLX model/runtime. The Mac build is a reproduction candidate, not a measured acceptance result. A CPU-only build can set both GPU backends OFF, but must be measured separately. Do not carry a CMake cache between platforms.

## 3. Obtain and verify the exact model

Use the existing Q4 release downloader documented in the root README, or download the publisher file at the pinned revision:

    mkdir -p models
    curl --fail --location --retry 3 --output models/Nanbeige4.3-3B-Q4_K_M.gguf https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF/resolve/fe50591c889c2beeb957f0bc39a9bec23783846f/Nanbeige4.3-3B-Q4_K_M.gguf

Expected size: 2,793,675,360 bytes. SHA-256: 13e6af49c47760a4f05cb438ca6d0828ff351f937e9f3fd78ae87a54b23c67d8. The profile launcher checks both before starting. A Q3 or Q8 substitution is a different experiment and deliberately fails this check. No DFlash drafter was used in the successful memory test.

## 4. Start the dedicated server

First validate the profile without starting inference:

    python3 tools/intent_memory/run_profile.py --server build/llama-intent/bin/llama-server --model models/Nanbeige4.3-3B-Q4_K_M.gguf

Then run in a dedicated terminal:

    python3 tools/intent_memory/run_profile.py --server build/llama-intent/bin/llama-server --model models/Nanbeige4.3-3B-Q4_K_M.gguf --run

On NVIDIA, optionally add --cuda-device 0. The measured host used device 1; do not copy that ordinal without checking. Leave it unset on macOS. Record the actual llama-server child PID from a process viewer, not the Python launcher PID. The Linux memory test needs the server PID and may terminate that process if its sampled budget is exceeded.

Effective configuration: loopback port 18080; 99 GPU layers; one slot; context 16384; Flash Attention on; K and V q8_0; extra prompt RAM cache zero; Jinja enabled; no warmup; reasoning budget 1024. --cache-ram 0 disables the additional RAM cache budget, not active-slot KV reuse. The launcher validates required flags but cannot guarantee their semantics on arbitrary forks.

    curl --fail http://127.0.0.1:18080/health
    curl --fail http://127.0.0.1:18080/v1/models

Record the model ID returned by /v1/models. Save server startup logs and memory allocation details. Do not proceed if the model is partially loaded, the template fails or the expected cache settings were rejected.

## 5. Execute acceptance gates in order

Create a fresh output directory such as results/intent-reproduction-YYYYMMDD. Do not overwrite the published reference evidence.

Infrastructure:

    python3 -m unittest discover -s tools/intent_memory -p 'test_*.py' -v

Expected reference: 32 tests pass. The OMP subprocess must actually be available; investigate skips and version mismatches rather than treating an incomplete suite as equivalent.

Real state continuity:

    python3 tools/intent_memory/benchmark_live.py --upstream http://127.0.0.1:18080 --output results/intent-live.json

Inspect all three results: current EUR constraint, completed migration and correct next work must survive database reopen. Exact preflight and upstream prompt counts must agree. Reference input was 290 tokens; changed templates may change the number, but must preserve count agreement and semantic checks.

Real OMP tool integration:

    python3 research/external-memory-2026-12-18/probe_nanbeige_omp.py

This probe uses fixed loopback ports 18080 and 18098, a temporary provider profile and two memory tools. Confirm both ports and archive its output. It is a read-only transport test. It writes its result into the research directory; copy the new result to the reproduction output directory and restore the committed reference if maintaining a clean checkout.

Linux NVIDIA sequential acceptance:

    python3 tools/intent_memory/benchmark_sequential.py --upstream http://127.0.0.1:18080 --server-pid ACTUAL_LLAMA_SERVER_PID --output results/intent-sequential.json

This executes model-generated Python with local user permissions. Use a disposable workspace/account for untrusted models. The script creates its temporary project, registers tasks, enforces dependencies, runs independent cumulative assertions, repairs failures, checkpoints and reopens state. It stops on a failed phase or monitor error. Wait for exit zero and inspect the final report; an older report file is not evidence that a new in-flight run finished.

Success requires 12/12, zero active tasks, 12 completion receipts, exact token-count agreement, no monitor errors/violations and all cumulative assertions. The reference used 16 calls; that is an observation, not an acceptance requirement. More calls can pass within the fixed maximum. Never change expected answers to obtain a green result.

The sequential monitor requires Linux /proc and nvidia-smi. It does not support Apple's unified memory. On macOS first run infrastructure, continuity and OMP integration. Implement/validate a platform-specific process-tree physical-memory monitor before claiming the same 8GB gate; do not disable monitoring and relabel the result. Record total physical footprint, memory pressure and swap alongside latency. The runtime itself is portable; the published memory acceptance probe is platform-specific.

## 6. Wire the actual coding workspace

Create a separate workspace and exclude .intent-memory from its Git repository. Start the backend as above, then:

    python3 tools/intent_memory/launch_omp.py --project /absolute/path/to/workspace --upstream http://127.0.0.1:18080 --model MODEL_ID_FROM_SERVER --objective "Implement the requested project with verified acceptance criteria"

For later sessions omit --objective; existing intent is preserved. Changing an existing objective must be explicit through the state CLI. The launcher creates isolated provider/config/agent paths and starts only its gateway; it leaves the model server under operator control. Full interactive launcher behavior remains a separate acceptance gate from the tested equivalent provider/adapter path.

Connections:

    OMP 17.3.5 -> http://127.0.0.1:8098/v1 -> controller -> http://127.0.0.1:18080/v1 -> GGUF
    OMP lifecycle hooks -> http://127.0.0.1:8098/prepare and /action -> SQLite + artifacts
    Controller -> backend /apply-template and /tokenize -> exact input accounting
    Verification -> explicit local argv -> evidence logs -> revision-bound completion

No network database, cloud inference, vector index or external MCP memory server is required. The two memory tools are registered by the extension. Do not also mount duplicate MCP versions. Ports are loopback-only and unauthenticated; do not publish them to the LAN.

Project data lives under .intent-memory: state.db plus SQLite WAL/SHM while active, artifacts, provider.ts, gateway.log and isolated OMP configuration. The gateway's default interactive budget is 16K context, 4096 output reserve and 10000 input target. The sequential fixture uses a stricter 6000 input target. The active tool allowlist is read, write, edit, bash, intent_state and intent_read. Check actual names and actual prompt tokens; startup discovery can still add material unless explicitly controlled.

## 7. Mandatory lifecycle and intent workflow

The agent must register objective, constraints and criteria before edits, create stable task IDs and dependencies, claim ready work at its current revision, and maintain a concrete next action. Before a long turn is removed, all still-valid requirements must exist in structured state and the agent must acknowledge checkpoint coverage. This is a semantic obligation checked by protocol/revision, not automatically inferred truth.

Before each request the gateway archives the transcript, retains static instructions and the current tool loop, loads current state, externalizes large results, counts the rendered prompt, persists a checkpoint and only then forwards. Missing coverage or oversized essential input fails closed. It never silently drops an unresolved tool pair or required static instruction.

Before completion, run each registered criterion with the verify action and require passing evidence at the current revision. A subsequent failing check overrides earlier success. Completed/cancelled/superseded work disappears from active tasks but remains in events and receipts. Revisited work requires a new task; historical text cannot reopen it automatically. The injected capsule includes the most recent eight terminal receipts and the total, while full history remains queryable.

Hooks are mandatory: session_start checks service availability; before_provider_request prepares the request; tool_result and agent_end archive evidence; session_stop rejects completion while active work remains or state is unavailable. The gateway repeats wire validation even if the host hook is bypassed. Tool reads are bounded; large serialized results become references. See tools/intent_memory/README.md for exact action commands.

## 8. Resume, backup and fault handling

Stop OMP and gateway before a simple directory-level backup, or use SQLite's online backup API while live. Preserve both database and artifacts. Never copy only an active state.db and discard its WAL. On another machine restore the state/artifacts directory, regenerate provider paths through the launcher, and verify state/history before resuming. Do not migrate credentials by copying an entire user profile.

If a stale revision fails, reread state and retry intentionally. If coverage fails, persist missing requirements, checkpoint and retry; do not increase the context blindly. If static instructions exceed budget, inspect OMP tools/MCPs/imported rules and reduce redundant material while preserving required controls. If completion fails, inspect current criterion evidence. If model output omits code, check reasoning/output limits and template behavior. If memory exceeds budget, preserve the failed report and inspect cache allocation and other processes before restarting.

Do not claim that retrieval guarantees the same result as keeping every token in context. Acceptance is demonstrated by requirement-update traps, completed-task preservation, dependency correctness and task tests. A production decision additionally needs several autonomous multi-rotation coding sessions, target-machine memory measurements and sustained end-to-end latency, including prefill.

# Oh My Pi startup-context audit for local Nanbeige

Research date: 2026-12-18. Scope: local Nanbeige GGUF through llama.cpp, approximately 8 GB inference allowance, 16K or 32K context. This is a source/documentation audit, not a benchmark or a measurement of the user's Mac. No live OMP configuration was changed.

## Findings

There is no established general requirement in the inspected sources for OMP to consume 22K prompt tokens before work starts. A particular installation can accumulate that much through built-in instructions, tool schemas/catalogs, context files, imported documents, skills, MCP server instructions, extensions, memory injections and restored history. The source explicitly supports reducing these inputs. The user's actual cause remains unmeasured.

Do not replace OMP merely to obtain compaction or external memory. OMP already provides both, plus an experimental notes-backed context rollover mode. First diagnose fixed startup overhead; no rollover mechanism fixes a fixed prompt that exceeds the desired window.

## Version and evidence

- Repository: https://github.com/can1357/oh-my-pi
- Examined main: 228372bd482b4e2fbcb127155fd364c497c9a782
- Latest release observed: v19.8.2, commit e3b95344b3f24c7bbe42c9e482b05419cd337a00.
- Verified in the release: tools.commands, tools.commandDocs, render-system, experimentalContextManagement, context-notes size limit, MCP namespace settings.
- Documentation is not perfectly synchronized with source. For example, the context web page says idleEnabled defaults to false; the release source declares true. Main also includes compaction methods omitted from the web page. Use explicit settings and inspect the installed version.

## 1. Measure before changing anything

Record omp --version, llama.cpp version/commit, exact model and quantization, server context size, number of slots, and the provider/model ID used by OMP. Do not infer the server's effective context from the model's advertised maximum. Preserve the working server and endpoint.

In a genuinely new OMP session, use:

- /context: inspect System prompt, System tools, System context, Instruction files, Skills, Messages, Auto-compact buffer and Free separately.
- /extensions: identify active, disabled and shadowed context sources.
- /tools: inspect the active tool surface.
- /mcp list: identify connected/available servers and configuration origins.
- /memory: inspect injected memory.

The inspected context-usage implementation calculates usedTokens separately from autoCompactBufferTokens. Free slack subtracts both. A hypothetical display with 6K actual content and 16K reserved would leave about 10K freely usable in a 32K window, but would NOT mean 22K input tokens were processed. This is an example, not a diagnosis. If usedTokens or server prompt_tokens really says 22K, investigate actual content.

Send one short, fixed prompt and capture the server-reported prompt tokens, newly evaluated versus cached tokens where exposed, time to first token, output tokens and decode timing. Frontend estimates can differ from the target tokenizer and chat-template serialization. Do not add cached tokens twice; check the endpoint's usage semantics. Avoid treating a character-count estimate as an exact Nanbeige count.

OMP has a dedicated inspection command. From the same project directory and with the same model selection, save these outputs locally:

    omp render-system > omp-system.full.txt
    omp render-system --tool-prompts > omp-tools.full.txt
    omp render-system --no-project > omp-system.no-project.txt
    omp render-system --no-skills > omp-system.no-skills.txt
    omp render-system --no-project --no-skills > omp-system.reduced.txt

Use --model with the exact configured selector if it differs from the default. This command creates an in-memory session, settles extension/MCP discovery, prints and disposes it. Its implementation makes no generation request, but discovery can start extensions or contact configured endpoints. The system and tool exports are separate; neither alone represents the full serialized chat request. Keep exports local, as they may contain project information. Do not use -p for comparison with an interactive session: print mode deliberately omits some interactive instructions.

## 2. Reduce fixed overhead without removing essential capabilities

### Tools

The released source defaults tools.commands to true and tools.commandDocs to catalog. Discoverable, infrequently used tools become bash commands whose --help is requested on demand, rather than full top-level schemas on every request. This requires bash to remain available. Without it, enabled tools stay top-level. Essential tools still consume context, and the catalog itself is not free.

If the installation has tools.commands disabled or tools.commandDocs set to inline, compare against catalog mode. These options are alternatives to blindly deleting all useful tooling. A small model may need additional help to use command discovery reliably; measure successful tool calls and task completion, not just tokens saved.

The CLI supports --tools read,edit,write,bash,grep,glob for an explicit basic coding surface. Verify the accepted names with the installed version and inspect /tools afterwards. This is not proof that extension or MCP inputs vanished. Keep any mandatory company/project controls.

### MCP

Inspect .omp/mcp.json, the user's OMP profile, project .claude and .codex configuration, project OpenCode files and root MCP files. OMP discovers several project-level formats; project imports may be surprising even when its own configuration looks small.

- Disable unused servers individually in a test profile.
- A server's instructions: false suppresses its system-prompt instructions while retaining its tools. Only do this when the omitted instructions are unnecessary for correct use.
- mcp.evalNamespaces can expose server tools through eval namespaces. The inspected source also has mcp.namespaceThreshold, default 12; larger servers are grouped. Treat this as a separate A/B experiment from command mounting.
- mcp.enableProjectConfig: false suppresses project-level discovery, not all user-level servers.
- An empty mcp.allowedServers list is not a deny-all setting; a nonempty list is an allowlist.

### Instructions and skills

OMP loads a user context file and project/ancestor context files. Files in the same directory follow precedence rather than necessarily all loading. Files in different directories accumulate. Extra filenames can add additional content. @path imports expand content recursively up to five levels, so a short AGENTS.md can pull in a large manual.

Use /context and /extensions to identify the actual loaded chain. Replace repeated guidance with a short shared rule. Move occasional workflows to skills and read reference documents on demand. Keep mandatory instructions intact. --no-context-files, --no-skills and --no-extensions are diagnostic isolation switches, not production defaults to apply blindly. --no-rules is similarly only a controlled diagnostic option.

SYSTEM.md can replace built-in instructions, but it does not automatically remove context files, skills and rules. A custom system prompt can impair tool use and coding reliability. Use it only after measuring the higher-level controls above.

## 3. Stable small-context baseline

The following is a proposed test profile, not a verified best configuration. Use a separate configuration overlay supported by the installed OMP version; do not overwrite the existing setup.

    tools:
      commands: true
      commandDocs: catalog
    compaction:
      enabled: true
      thresholdTokens: 12288
      reserveTokens: 4096
      keepRecentTokens: 4096
      summaryMaxTokens: 1536
      methodOrder: [shake, soft]
      midTurnEnabled: true
      asyncEnabled: false
      idleEnabled: false
      autoContinue: true
      experimentalContextManagement: false

Configure 16,384 tokens consistently in OMP's model entry and the existing llama.cpp server. Keep one active inference request/slot. Set a bounded response allowance, initially around 2K tokens, leaving room for tool results; increase only after measuring. Do not change the quantization or backend during this context experiment.

For a 32K intermediate test, an initial thresholdTokens of 24,576 can be compared with the 16K profile while keeping summary and recent-tail targets bounded. These are tuning hypotheses, not universal values.

shake elides recoverable bulky content without an LLM summary. soft summarizes older history using a model. Verify the configured compaction model remains local; a method described as local compaction does not guarantee that its configured inference provider is local. asyncEnabled is off initially to avoid overlapping speculative summarization on one constrained inference process. Re-enable only if task latency improves without exceeding memory.

Current source contains small-window safeguards: default reserves may fall back to proportional sizing, and recent-tail retention is clamped to a recovery budget. Thus the 20K keepRecentTokens default is not proof that the runtime always retains 20K on a 16K model. Explicit small budgets still make intent and comparisons clearer.

snapcompact encodes text into images and requires vision support. It is not appropriate for this text-only Nanbeige setup. remote requires an actual supported server compaction API; generic OpenAI-compatible chat completions alone do not establish that capability.

## 4. Native notes-backed rollover: closest match to the requested behavior

The released setting compaction.experimentalContextManagement is false by default. Enabling it adds context_notes and new_context to supported sessions. The implementation provides:

- A branch-specific notebook stored in the session journal and flushed to disk.
- A maximum of 16,384 UTF-8 BYTES for notes, not 16K model tokens. Aim well below that limit.
- A new_context request consumed at a safe lifecycle boundary after tool results are journaled.
- A rebuilt working context containing the notebook, retained recent tail and relevant initiating/latest requests and corrections.
- Access to the original branch transcript through history://current/full.

This rollover is explicitly not an automatic LLM summary of everything. Its quality depends on maintaining useful notes and retrieving omitted facts. It preserves the active session branch, not an unlimited attention window. A separate /new session and /clear have different semantics; the note lookup stops at reset boundaries. Cross-session memory is a separate facility.

Test this as profile B, after the stable baseline: enable the experimental setting, confirm both tools appear and verify history access. Keep the notebook small and current: task, constraints, decisions, edited files, test evidence, rejected approaches and next step. Do not load the complete history back into each new window; use targeted search/read with output limits.

Source tests cover repeated rollovers, initiating requirements, user corrections, journal reopening and tool-batch ordering. These tests were inspected, not executed here, and do not establish Nanbeige's ability to operate the feature reliably. Fixed system/tool overhead still survives a rollover.

## 5. Cross-session memory alternatives already in OMP

- sharpshooter: short architecture/product/style decision files injected into later sessions. Additional inference extracts/merges decisions, using smol unless configured otherwise.
- mnemopi: searchable local database with a local embedding model and optional fact extraction. Its extra model/process memory counts against the machine budget. llmMode none skips the extraction step, not necessarily embedding work.
- local: background batch summaries of earlier sessions; not item-level searchable memory.
- hindsight: server-backed memory, potentially another service/machine.

Do not enable all layers simultaneously. First measure native context controls. Context Mode is an optional tool-output indexing layer if native spill/history recovery is insufficient; it is not required to make OMP function. Adding another layer can itself add tools and instructions.

## 6. Acceptance tests and decision criteria

Create a matrix: existing setup; catalog tools; trimmed instructions/MCPs; stable 16K compaction; experimental 16K rollover. Change one group at a time. Test identical coding tasks and sampling settings, including one long workflow spanning at least three context boundaries.

Record fixed startup tokens, populated context before/after rollover, server TTFT, decode tokens/s, total task time including maintenance, number of unnecessary repeated actions, recall correctness, peak unified memory and swap. Run cold and prefix-cached follow-ups. Do not equate a cache hit with a smaller KV footprint: cached input can avoid prefill while its populated context remains present.

Require retrieval of an early exact identifier, preservation of a later correction, continuation of unfinished work, and recovery after process restart. Verify tools can read, edit, run tests and interpret failures. Reject a smaller prompt if it causes materially more failed tool calls or lost requirements.

A target of roughly 3–5K fixed prompt tokens is a design objective to test, not a measured OMP baseline or guarantee. If fixed content remains 22K, a 16K model context is infeasible until that content is reduced. If fixed content is already small and the displayed total was mostly reserve, fix accounting/configuration expectations instead of removing useful instructions.

## Sources

- https://omp.sh/docs/context
- https://omp.sh/docs/context-files
- https://omp.sh/docs/memory
- https://omp.sh/docs/mcp
- https://github.com/can1357/oh-my-pi/releases/tag/v19.8.2
- https://github.com/can1357/oh-my-pi/blob/e3b95344b3f24c7bbe42c9e482b05419cd337a00/packages/coding-agent/src/tools/settings.ts
- https://github.com/can1357/oh-my-pi/blob/e3b95344b3f24c7bbe42c9e482b05419cd337a00/packages/coding-agent/src/session/context-settings.ts
- https://github.com/can1357/oh-my-pi/blob/e3b95344b3f24c7bbe42c9e482b05419cd337a00/packages/coding-agent/src/tools/context-notes.ts
- https://github.com/can1357/oh-my-pi/blob/e3b95344b3f24c7bbe42c9e482b05419cd337a00/packages/coding-agent/src/session/context-notes.ts
- https://github.com/can1357/oh-my-pi/blob/228372bd482b4e2fbcb127155fd364c497c9a782/packages/coding-agent/src/session/context-usage.ts
- https://github.com/can1357/oh-my-pi/blob/228372bd482b4e2fbcb127155fd364c497c9a782/packages/agent/src/compaction/compaction.ts

Knowledge labels: OMP-STARTUP-22K, OMP-16K-BUDGET, OMP-NATIVE-ROLLOVER.

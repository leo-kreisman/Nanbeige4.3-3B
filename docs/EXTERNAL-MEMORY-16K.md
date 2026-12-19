# External memory for a 16K local context

Research date: 2026-12-18. Documentation review only; no local latency or recall benchmark was performed.

## Recommended starting point

Keep Nanbeige GGUF on the existing llama.cpp server. Use Pi as the agent with automatic compaction, and Context Mode for local searchable tool-output storage. No model conversion is necessary. Explicitly advertise the same 16,384-token limit to the client and server. One active request and one inference slot keep memory accounting simple.

Pi provides automatic rolling summaries; Context Mode keeps large tool outputs outside the prompt in SQLite FTS5 and exposes search/resume tools. These solve complementary problems. Neither provides lossless unlimited model attention. Store the original transcript separately and retain source identifiers so facts omitted from summaries can be retrieved.

## Proposed budgets, not measured settings

Start compaction at approximately 12,288 populated tokens with a 4,096-token reserve. Keep approximately 4,096 recent tokens. Aim for a 1,000–2,000-token structured summary. Include goal, constraints, accepted decisions, completed work, pending work, exact identifiers and source references. Limit retrieved excerpts to approximately 1,000–2,000 tokens per request. Count system instructions and tool schemas inside the total budget; trim these if necessary. Reserve covers output and tool-result growth, not an additional context allocation.

Pi's documented defaults reserve 16,384 tokens and retain 20,000 recent tokens. They are unsuitable unchanged for a 16K context. Its trigger is contextTokens > contextWindow - reserveTokens. Configure reserveTokens and keepRecentTokens explicitly. A summary-size target requires instructions or a custom compaction extension; it is not guaranteed by those two settings.

Compact before overflow, not after a tool result has already exceeded capacity. Keep tool-call/result pairs together. Write the summary and durable state before dropping old messages. A failed compaction must preserve the existing transcript and surface a recoverable error.

## Persistence and retrieval

1. Append every turn to an on-disk transcript with stable IDs.
2. Keep verified constraints and project decisions in a small durable state file.
3. Index large logs, documents and command results locally.
4. Before a request, retrieve only relevant passages and track their source IDs.
5. On compaction, rebuild the working prompt from stable instructions, durable state, summary and recent turns.
6. Keep the model loaded. A fresh working context does not require restarting the inference server.

Context Mode's local plugin uses SQLite FTS5 and does not require a separate embedding model. Its hosted Gateway is a separate product; do not assume hosted memory features are included in the local plugin. Context Mode documents a snapshot of at most 2,048 bytes on compaction, plus ctx_resume and ctx_search.

## Alternatives

Mem0 offers persistent fact extraction and retrieval and is useful for memory across conversations or agents. It requires explicit integration and a fully local configuration of inference, embeddings and storage for an offline deployment. It is not by itself the complete 16K compaction scheduler. Managed-platform benchmark results should not be presented as results for the open-source SDK.

Letta provides a broader stateful-agent platform. Its repository establishes self-hosted agent support, but the old local-provider/context-window documentation URLs returned 404 during this review. Exact current Nanbeige/llama.cpp integration and resource consumption were not verified, so it is not the first recommendation here.

## Performance limits and validation

A shorter populated context can reduce attention work, KV memory and prompt processing. It does not remove Nanbeige's layer computation or guarantee a specific tokens-per-second result. Compaction itself costs inference time and changes the prompt prefix, potentially causing a fresh prefill. Preserve the stable prompt prefix between compactions; avoid compacting on every turn. External SQLite memory is historical-data storage, not SSD weight offloading.

Compare baseline and memory-enabled runs using the same model, quantization, sampling, prompts and actual populated contexts. Measure decode tokens/s, time to first token, full task wall time including summaries/search, peak unified memory, swap, and task correctness. Test at least three compaction cycles, process restart, exact identifier recall, superseded decisions, unfinished tool calls and recovery from failed summarization. Keeping history on disk is not evidence that retrieval succeeds.

## Sources

- Pi compaction: https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/docs/compaction.md
- Pi local inference: https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/docs/llama-cpp.md
- Context Mode local plugin: https://github.com/mksglu/context-mode
- Mem0: https://github.com/mem0ai/mem0
- Mem0 OSS features: https://docs.mem0.ai/open-source/features/overview
- Letta: https://github.com/letta-ai/letta
- llama.cpp server: https://github.com/ggml-org/llama.cpp/tree/master/tools/server

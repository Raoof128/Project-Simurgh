# Phase 30 · Colab engineering checks

28 December 2026 · [Study](README.md) · [Protocol](PROTOCOL.md) · [Offline controls](OFFLINE.md)

## Scope fixed before dispatch

Only the public fixtures are eligible. These checks exercise request handling and receiver timing in step 6. No pilot, development or counted task may enter the runner. There is no comparison of model ability, deadline effects or visibility effects. No answer may guide study task selection. The human pilot remains outstanding.

Use one Colab L4 from existing capacity, up to 80 minutes including setup, with no new purchases or paid API calls. Use [the pinned weights and sampling flags](../../../tools/assurance-excerpts/colab_panel.py), llama.cpp b13722 for Inkling 2 Mini NVFP4 first and vLLM 0.36.0 for Granite 4.2 8B FP8 second. Use one slot, 8,192 context tokens, a 4,096-token generation limit, no prefix reuse and no warm-up comparison. The first request includes cold-start effects. Verify that the engine is idle before admitting another job.

The [schedule](../../../tools/assurance-visibility/qa_panel.py) has SHA-256 `7ed5d90552b8a75fa8b5a61f4aa9c205b15024e3afcc358d0212edc4113a78f7`. Each engine gets the same 24 jobs. Each of six families contributes one permission pair per deadline. The two deadlines use different contexts. Visible and empty panels alternate by family and deadline. The mask stays out of inference. Check token counts separately on all 12 public contexts. No candidate filler has human clearance.

Use one user message per request, seed 1,000 × (1 + zero-based job index) + turn number, at most one lookup, then a fresh request within the original deadline. No retries. Report malformed answers and missing usage. Stop on three consecutive infrastructure failures, a receiver or replay failure, outstanding work that fails to drain, exposure, access loss or insufficient remaining time. Keep raw text out of the records. A digest cannot authenticate an inference or reconstruct invalid text.

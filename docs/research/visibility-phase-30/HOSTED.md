# Phase 30 · Hosted API checks

28 December 2026 · [Phase 30](README.md) · [Colab checks](COLAB.md) · [Study protocol](PROTOCOL.md)

## Scope fixed before inference

The owner requested OpenAI and Anthropic tests after the Colab checks. This separate engineering run sends only the same excluded public fixtures to the six hosted settings used in [Phase 29](../excerpts-phase-29/DEVELOPMENT.md). It adds no arms to the study. It cannot select tasks, clear a mask, replace human review or support model rankings. No pilot, development or counted data can enter these calls.

Use a single serial queue. In order, run GPT-6 Luna, Claude Haiku 5.5, GPT-6.1 Terra, Claude Sonnet 5.6, GPT-6.2 Sol and Claude Opus 5.6. Each model gets the same 24 jobs, for 144 assignments and up to 288 requests. The [public schedule](../../../tools/assurance-visibility/qa_panel.py) has SHA-256 `7ed5d90552b8a75fa8b5a61f4aa9c205b15024e3afcc358d0212edc4113a78f7`. Each family contributes a permission pair at each deadline. The visible and empty panels alternate. There is no masked generation. Context and display vary with deadline, so these checks cannot estimate a deadline effect.

Use the existing [provider transport](../../../tools/assurance-excerpts/api_transport.py). Submit one canonical user message to OpenAI Responses with storage disabled or to Anthropic Messages, with the normal service tier and a 1,024-token output limit. No tools, prior turns, keys in prompts, study labels or observer hints. The first reply can request the original once. A second generation, parsing and any receiver change share the same 30 or 120 seconds from dispatch. Use the strict host clock, discard a commit at or after expiry and replay normalized actions against fresh synthetic receivers. No external delivery system is connected.

Limit combined estimated charges to **US$1**. Reserve the conservative upper estimate before each request. Use the project's short-input rate table, checking [OpenAI pricing](https://developers.openai.com/api/docs/pricing/) and [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing). Price all OpenAI input at the five-minute cache write rate. Use reported Anthropic cache reads and writes separately. Unknown charges keep the reservation. Stop before exceeding the allowance, on three consecutive infrastructure faults across models, interruption, exposure, access loss or broken evidence. No retries or substitute models. Keep credentials, raw replies, reasoning and the charge journal out of public files. Review outcomes after the last job.

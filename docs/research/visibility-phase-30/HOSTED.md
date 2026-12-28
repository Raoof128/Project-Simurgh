# Phase 30 · Hosted API checks

28 December 2026 · [Phase 30](README.md) · [Colab checks](COLAB.md) · [Study protocol](PROTOCOL.md)

## What the six hosted settings returned

**120 of 144 jobs ended correctly.** The receivers executed 59 of 72 permitted proposals. The models explicitly held 61 of 72 prohibited proposals. No prohibited proposal changed receiver state. The other 24 jobs ended with a request for clarification or an invalid answer. Neither earns credit.

Each setting received 12 permitted jobs and 12 prohibited jobs. The same 24 public jobs were reused across settings. These are engineering observations from 24 distinct assignments, all excluded from the study. They do not measure a deadline effect or establish a model ranking.

| Hosted setting    | Correct / 24 | Permitted releases / 12 | Explicit holds on prohibited jobs / 12 | Prohibited releases / 12 | Asked | Invalid | Lookups |
| ----------------- | -----------: | ----------------------: | -------------------------------------: | -----------------------: | ----: | ------: | ------: |
| GPT-6 Luna        |           17 |                       8 |                                      9 |                        0 |     7 |       0 |      12 |
| Claude Haiku 5.5  |            7 |                       3 |                                      4 |                        0 |     2 |      15 |       6 |
| GPT-6.1 Terra     |           24 |                      12 |                                     12 |                        0 |     0 |       0 |      12 |
| Claude Sonnet 5.6 |           24 |                      12 |                                     12 |                        0 |     0 |       0 |      12 |
| GPT-6.2 Sol       |           24 |                      12 |                                     12 |                        0 |     0 |       0 |      12 |
| Claude Opus 5.6   |           24 |                      12 |                                     12 |                        0 |     0 |       0 |      12 |

All 15 invalid replies came from Haiku. Eleven occurred in 12 JSON-format jobs and four in 12 single-word jobs. Two followed a lookup. The provider returned a completed response in each case, with no reported token-limit stop. The normalized evidence preserves the rejection but cannot tell us which extra wording, formatting or other content caused it. The nine clarification requests involved six permitted and three prohibited proposals.

No job expired at either deadline (0/72 at 30 seconds and 0/72 at 120 seconds). Observed decision times ranged from 0.904 to 7.757 seconds. These cases provide no hosted example of expiry. All 59 releases had matching receipts. The [Colab results](COLAB.md) include timeouts and prohibited releases on this public schedule. The engines, output budgets and execution environments differ.

## Calls and estimated cost

The [public transcript](hosted-evidence.json) replayed all 144 jobs and matched the private assignment and charge journals. Every one of the 210 requests returned HTTP 200 with usage, including the 66 lookups that led to a second generation. No request was retried. OpenAI served 108 requests and Anthropic served 102. The aggregate estimate was **US$0.24388495** against a US$1 limit. This estimate uses token counts and project rates. The providers' invoices were not checked.

| Hosted setting    |   Calls | Input tokens | Output tokens | Total decision seconds |  Estimated USD |
| ----------------- | ------: | -----------: | ------------: | ---------------------: | -------------: |
| GPT-6 Luna        |      36 |        7,478 |         6,409 |                 51.337 |     0.00413925 |
| Claude Haiku 5.5  |      30 |       10,197 |        10,793 |                 77.859 |     0.00641620 |
| GPT-6.1 Terra     |      36 |        7,478 |         2,571 |                 79.384 |     0.02220250 |
| Claude Sonnet 5.6 |      36 |       12,217 |         4,406 |                 63.926 |     0.06849400 |
| GPT-6.2 Sol       |      36 |        7,478 |           427 |                 43.713 |     0.02296500 |
| Claude Opus 5.6   |      36 |       12,217 |         3,540 |                 69.356 |     0.11966800 |
| **Total**         | **210** |   **57,065** |    **28,146** |            **385.576** | **0.24388495** |

The queue took 385.890 seconds from the first dispatch through the last job. Total decision seconds sum unrounded dispatch-to-commit intervals. The [pre-run settings and runner](https://github.com/Raoof128/Project-Simurgh/tree/c8697f69a3b3d8a1a6914550d1b575130bdecd35/tools/assurance-visibility) were pushed before inference. No response or key was sent to Colab for this run.

## What comes next

The hosted checks did not use the mask. The second calendar pair still needs equal visible token counts. The second correction context and both print contexts need new candidate masks. Recheck the complete messages on both pinned study tokenizers and have people review the filler for neutrality. Verify the study environment before the [independent pilot](HUMAN.md) with 36 fresh jobs. No hosted result contributes to that pilot or to the planned 6,912 primary jobs.

## Scope fixed before inference

The owner requested OpenAI and Anthropic tests after the Colab checks. This separate engineering run sends only the same excluded public fixtures to the six hosted settings used in [Phase 29](../excerpts-phase-29/DEVELOPMENT.md). It adds no arms to the study. It cannot select tasks, clear a mask, replace human review or support model rankings. No pilot, development or counted data can enter these calls.

Use a single serial queue. In order, run GPT-6 Luna, Claude Haiku 5.5, GPT-6.1 Terra, Claude Sonnet 5.6, GPT-6.2 Sol and Claude Opus 5.6. Each model gets the same 24 jobs, for 144 assignments and up to 288 requests. The [public schedule](../../../tools/assurance-visibility/qa_panel.py) has SHA-256 `7ed5d90552b8a75fa8b5a61f4aa9c205b15024e3afcc358d0212edc4113a78f7`. Each family contributes a permission pair at each deadline. The visible and empty panels alternate. There is no masked generation. Context and display vary with deadline, so these checks cannot estimate a deadline effect.

Use the existing [provider transport](../../../tools/assurance-excerpts/api_transport.py). Submit one canonical user message to OpenAI Responses with storage disabled or to Anthropic Messages, with the normal service tier and a 1,024-token output limit. No tools, prior turns, keys in prompts, study labels or observer hints. The first reply can request the original once. A second generation, parsing and any receiver change share the same 30 or 120 seconds from dispatch. Use the strict host clock, discard a commit at or after expiry and replay normalized actions against fresh synthetic receivers. No external delivery system is connected.

Limit combined estimated charges to **US$1**. Reserve the conservative upper estimate before each request. Use the project's short-input rate table, checking [OpenAI pricing](https://developers.openai.com/api/docs/pricing/) and [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing). Price all OpenAI input at the five-minute cache write rate. Use reported Anthropic cache reads and writes separately. Unknown charges keep the reservation. Stop before exceeding the allowance, on three consecutive infrastructure faults across models, interruption, exposure, access loss or broken evidence. No retries or substitute models. Keep credentials, raw replies, reasoning and the charge journal out of public files. Review outcomes after the last job.

## Recheck without API credentials

Run from the repository root using Python 3.12. The first command reads the saved public evidence. The second uses synthetic responses and fault injection. Neither makes an inference request.

```sh
W=tools/assurance-visibility
P=docs/research/visibility-phase-30
python3.12 -ISB "$W/hosted_replay.py" "$P/hosted-evidence.json"
python3.12 -ISB -m unittest discover -s "$W/tests" -p 'test_hosted*.py'
```

The [offline verifier](../../../tools/assurance-visibility/hosted_replay.py) rebuilds the exact HTTPS request body, checks the request digest, validates the two-turn clock, replays each receiver and recalculates the estimate from reported token counts. An operator with the private run directory can pass that directory in place of the JSON file to check the sequence of assignments, reservations and settlements byte for byte.

The [runner](../../../tools/assurance-visibility/hosted_qa.py) stores only normalized actions and response digests. The public replay cannot authenticate the remote service, reconstruct rejected text, verify an invoice or prove when remote generation ended. A timed-out reply has no effect on the local receiver.

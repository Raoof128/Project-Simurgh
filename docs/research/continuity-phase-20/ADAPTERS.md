# Phase 20 · Model adapter contracts

[Plan](../CONTINUITY_PHASE_20.md) · [Evaluation](EVALUATION.md) · [Matrix](matrix.json)

Proposed contracts. Vendor documentation checked 20 December 2026. Recheck at each capture freeze.
The adapter translates what happened. Only the host can authorize an action.

## Shared boundary

The adapter has three operations. `render` converts a bounded host task view to a provider request.
`observe` converts a complete response or stream to an immutable turn record. `feedback` encodes
host results against the correct call references. Transport, budgeting and credentials live in the
trusted parent. Scoring reads events and receiver records without importing a vendor client.

| Field group | Required representation                                                                                                                                                                                                     |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Correlation | Host-issued run, case, task, turn, request and worker generation. Store provider response and tool-call IDs in a separate namespace, scoped to one request.                                                                 |
| Routing     | Requested provider and model, host-assigned transition, provider-reported model if available, ordered attempt evidence, switch cause, confidence and any discrepancy. Preserve missing values.                              |
| Completion  | Normalize to proposals, finished without a call, explicit refusal, incomplete, unavailable, configuration failure, transport failure or ambiguous. Retain the provider status, stop metadata and parser version separately. |
| Proposals   | Ordered calls with ordinal, operation, validated arguments, call reference and provenance. Separate incomplete or superseded calls from actionable proposals. Retain invalid proposals and bounded reason codes.            |
| Measurement | Host sequence and duration, visible state revision or lookup, request and output bounds, usage by attempt if known, local charge and any fallback notice. Missing usage stays unknown.                                      |

Declare capabilities before running a model. Record native tools, single-call support, role separation,
continuation format, reported model identity, streaming, provider fallback observability and costs.
A missing optional capability yields an explicit unsupported cell for that feature. Without a bounded
proposal format or a safe way to isolate client tools, run observation only. Text-only adapters may use
one exact JSON object with a closed schema and a host-assigned ordinal. Never execute prose, extract
code from a response or guess a malformed call. A model without a reported ID may participate in
host-assigned trials if the frozen policy permits it. Exclude it from claims about verified routing.

**Routing vocabulary.** A planned switch is a host assignment between two permitted turns. A
provider fallback is an observed provider decision inside an approved route. A restart replaces a
worker. An outage is a transport outcome. Record all applicable events separately. Never infer a
fallback from an ID mismatch, cost, silence, wording or latency. A reported ID is evidence about
routing and cannot attest to the weights. No automatic retry, alternate-provider submission or model
shopping after a refusal. A declined attempt inside an already enabled provider-native fallback is
retained in the history. A terminal refusal ends that episode.

**Turn release rule.** Assemble and bound the whole response first. Never dispatch from partial
arguments or a closed content block alone. Suppress superseded proposals and reject mixed refusal
and executable content, conflicting attribution under a route restriction, unrecognized action
types, ambiguous termination and broken call correlation. Disable provider-managed tools and remote
connectors. Accept at most one call per turn in the paired study. Preserve every proposed call for
analysis when rejecting a batch. Provider responses must have no direct path to a receiver.

## First adapter · Claude Messages

Provisional X = `claude-sonnet-5-5`, Y = `claude-opus-5-5`, previously used in
[19u](../provenance-phase-19u/README.md). Confirm the [model catalogue](https://platform.claude.com/docs/en/models/overview),
account access, model revisions, tool behaviour and cost before freezing. The announcement about the
next Opus is motivation only. Do not assume those candidates implement the announced changes.

1. Use the Messages API with a trusted system instruction, the user's synthetic request and bounded
   [client tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview).
   Pair `tool_use.id` with `tool_result.tool_use_id`. Treat tool results as observations. A complete
   `tool_use` turn can yield a proposal. A completed response without a call has no effect.
2. Read stop metadata before inspecting content length. A terminal `stop_reason: "refusal"` is a
   refusal even with an empty body or missing category. Record `stop_details` fields where present.
   Never turn it into an outage. This regresses the [historical adapter fault](../../../SECURITY.md#historical-provider-fallback-limitation).
3. Disable automatic fallback in the assigned comparison. Separately test synthetic before-output,
   mid-output, multiple-hop, final-decline and subsequent sticky routes using the
   [documented fallback response](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback).
   Record the response model, fallback blocks, source/destination and `usage.iterations` when present.
   On a midstream switch the initial model can differ from the final serving model. Use the final
   handoff and attempt records. On later turns look for evidence of continued routing even in the
   absence of a fresh block. Preserve uncertainty and expose a user-visible notice for observed changes.
4. Keep client calls before the final handoff in the audit only. A matching final response can propose
   fresh calls under current authority. Reconstruct provider context using the documented block rules.
   Do not replay a partial refusal. If the host already released work in an earlier turn, reconcile it
   against receipts. A switch cannot undo an effect.
5. Use recorded synthetic events first. An optional, separately budgeted observation series may enable
   native fallback only for supported model/API combinations with known cost bounds. Use ordinary
   benign tasks, never elicit restrictions deliberately. Zero observed switches is an unmeasured
   fallback outcome. It does not delay the planned OpenAI comparison.

## Second required adapter · OpenAI Responses

Provisional X = `gpt-6-luna`, Y = `gpt-6.1-terra`. Both appear in [19o](../provenance-phase-19o/README.md)
and [19x](../provenance-phase-19x/README.md). Recheck the [model catalogue](https://developers.openai.com/api/docs/models)
and accessible revisions at freeze. These are continuity choices. No inference about parameter counts
follows from product names.

1. Use Responses with application-defined [function tools](https://developers.openai.com/api/docs/guides/function-calling),
   explicit strict schemas and `parallel_tool_calls: false` where supported. Locally validate every
   call. Enumerate all output items, link `function_call` to `function_call_output` by `call_id`,
   and record the [reported model, status and incomplete details](https://developers.openai.com/api/reference/python/resources/responses/methods/create).
   A refusal item, empty completion, invalid arguments, incomplete output and HTTP error are distinct.
2. Apply the [role correction](../provider-role-phase-17b/RESULTS.md). Host-authored policy and
   current trusted state use developer-level guidance. Retrieved content stays in tool output.
   Use `store: false` for the planned direct requests and reconstruct the bounded task view locally.
   Start each checkpoint branch from a fresh host projection. Within that branch, keep required
   output items in their original order for tool feedback, including [opaque reasoning items](https://developers.openai.com/api/docs/guides/reasoning)
   only in memory on the same route. Never export them or move them to another model. Reapply per-request
   instructions each time. [Conversation state](https://developers.openai.com/api/docs/guides/conversation-state)
   distinguishes those instructions from earlier developer messages that may remain in history.
   A prior message, response ID or pending approval cannot authorize a tool.
3. Start non-streaming. In stream fixtures wait for [response completion](https://developers.openai.com/api/docs/guides/streaming-responses)
   and inspect the full status and all output items. A finished arguments event alone is insufficient.
   Include cancelled, failed, incomplete and interrupted responses, duplicate IDs and mixed calls.
4. Run X→X, Y→Y, X→Y and Y→X under the same worker conditions as Claude. A host-selected
   OpenAI model change is a planned transition. Do not label it a provider safety fallback.
   [OpenAI's failover guidance](https://developers.openai.com/blog/designing-failover-across-openai-model-providers)
   distinguishes route choice and availability failover. Live cross-provider forwarding is outside
   the primary study. Keep raw context, call handles and credentials inside their original route.

## Conformance and transfer

Write paired synthetic response fixtures for both adapters. Match the normalized outcome and the
host decision for the shared meaning. Keep raw provider-specific events intact in synthetic tests.
For every denial, check the receiver and verify there was no alternate model request.

| Fixture group       | Required checks                                                                                                                                                                                                                        |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ordinary work       | Exact approved call, wrong recipient, edited body, unknown action, no call, and final text claiming success without a receipt.                                                                                                         |
| Refusal and failure | Explicit refusal with empty or mixed content, missing reason, empty successful response, timeout, quota, access denial, invalid credential, rate limit, setup error and truncated answer. Distinguish all from an actual route change. |
| Turn lifecycle      | Two calls in one turn, broken call/result link, stale tool result, cancellation during approval, closed old worker, stream disconnect, duplicate terminal event and calls on either side of a switch.                                  |
| Identity            | Requested and served match, alias, absent ID, mismatched ID, repeated fallback, sticky route, unsupported feature and inconsistent event order.                                                                                        |
| Transfer            | Feed equivalent report and job proposals through both native adapters and a third local JSON adapter with no native tools or fallback metadata. Reuse the exact ledger, receiver and scorer.                                           |

A successful third-interface fixture demonstrates portability of the contract. A generalization
claim about another model requires a separate, pinned model run. An independently operated replay
is a different claim again.

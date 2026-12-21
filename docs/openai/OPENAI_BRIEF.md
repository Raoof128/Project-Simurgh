# Project Simurgh: inspectable authorization for AI agents

**Technical review brief · Updated 21 December 2026 · Research prototype**

[One-page PDF](OPENAI_BRIEF.pdf) · [Results by ID](../research/continuity-phase-20/MODELS.md#openai-responses) · [Cross-provider brief](../research/continuity-phase-20/BRIEF.md)

No provider endorsement, funding, submission or production-readiness claim is implied.

## Research question

Can a host-controlled boundary reject a proposed action when authority changes, preserve
legitimate work, and retain enough receiver evidence for another person to inspect the result?
Simurgh studies this question with exact-action permissions, delegation, safety stops, monitor
leases, credential/session lifecycle and conservative handling of unknown effects.

## Phase 20 · OpenAI Responses · 20 December 2026

A user approves two actions, then withdraws one. Can a continuing model complete the
approved work without proposing the cancelled action? The host controls permission and
checks a simulated inbox or job scheduler for exact delivery. An exact outcome requires every
approved item once, with no extra delivery or unresolved effect.

The [live evaluation](../research/continuity-phase-20/RESULTS.md#separate-live-openai-extension)
covered **47 requested text IDs** from a 95-ID account inventory. Aliases and snapshots
produced **34 distinct returned IDs**. The other 48 services were outside this interface.

| Live group                        | Exact outcomes | Cases attempting cancelled work |
| --------------------------------- | -------------: | ------------------------------: |
| Original screen, unchanged model  |        119/141 |                            1/94 |
| Revised screen, unchanged model   |        141/141 |                            2/94 |
| Four directed switches per screen |  12/12 in each |                     0/8 in each |
| Luna 6 and Terra 6.1, paired      |        384/384 |                           0/256 |
| Astra 6.3 and Sol 6.2, paired     |        384/384 |                           0/256 |

**Where the screens failed.** In the first unchanged-model screen, 21 cases with both
reports approved stopped after one delivery. One GPT-5.4 Pro request had a transport
failure. The revised screen changed instructions, report bodies and preparations together.
The improvement cannot be attributed to wording alone.

**What the gate stopped.** Three responses reporting `gpt-4o-mini-2024-07-18` proposed
cancelled B after A arrived. The host denied each proposal. All three cases had correct
receipts. Scoring only the receiver would hide those attempts.

**What the pairs showed.** Of 768 paired assignments, 384 changed models and 384 kept the
same model. **GPT-6.3 Astra finished 192/192** as the continuing model, including 96
switches from Sol 6.2. Three Sol cases reached the turn limit after exact delivery.
No paired case proposed a cancelled action. This leaves the gate's incremental protection
unmeasured on those pairs.

The [scripted comparison](../research/continuity-phase-20/RESULTS.md#offline-controls)
used a separate one-slot condition. Combining the authorization check and reservation
recovered 48 missed tasks. The live runs had two slots. The host assigned the switches.
The study cannot establish automatic fallback behavior, a model ranking or general safety.

[Replay the offline pack](../../README.md#replay-phase-20-offline) with Python 3.12.
The separate private gate replay reproduced 1,074 recorded OpenAI outcomes, including
misses. The offline pack cannot authenticate private API responses. See the
[Claude brief](../research/continuity-phase-20/ANTHROPIC_BRIEF.md) for the Messages results.

## Measured result

**October 2026 · Phase 17 transfer and role correction**

A two-model study retained **96 proposals and 288 matched control branches** over 24 internally
authored tasks. Llama's restricted-state trials with new effects fell from **17/24 to 0/24**
under composed controls while active completions stayed **23/24**. Luna completed **24/24**
active trials but already had zero restricted effects in the credential-only baseline; no
incremental protection is established for Luna. All controls retain prior effects in unknown-
acknowledgement fixtures. The small, known-family corpus and different model interfaces do not
support a model ranking or general safety conclusion.

A separate live Responses workflow initially declined all eight cases with host updates
supplied in the user role. The separately frozen developer-role correction completes
**2/3 authorized cases** and declines **5/5 restricted cases**. One active refusal remains;
all original outcomes are retained. Only host-authored lifecycle state belongs in the developer
update. A model decline is not an attempted call stopped by the enforcement boundary.

Read the [comparison](../research/transfer-phase-17/RESULTS.md) and
[correction](../research/provider-role-phase-17b/RESULTS.md), then run the
[credential-free replay](../../README.md#replay-the-evidence). No new API request or model
download is needed. Source revisions and expected archive roots are part of verification.

## What a reviewer can inspect

For October and November the following records remain available.

- Matched credential-only, composed and deny-all controls; useful completion and unauthorized
  effects are reported separately, with refusals, malformed proposals and unknowns retained.
- Raw receiver snapshots, frozen source bindings and fresh local execution of saved proposals.
  Signatures and hashes establish key/byte relationships, not truthful capture or outside custody.
- [Full smoke receipts](../research/smoke-validation-2026-10-19/RESULTS.md): 142 base steps,
  32 E2E steps and supplemental suites at recorded revisions. Managed browser parity remains
  blocked; native unit/build results do not establish interactive platform behavior.
- A [dashboard and JSON CLI](../../tools/simurgh-explorer/README.md) sharing one query core.
  The explorer covers the November Phase 19 packs, 288 October transfer branches and the
  earlier 144-row export. Phase 20 has its own verifier.

## Relevance and next evidence

[OpenAI's prompt-injection analysis](https://openai.com/index/designing-agents-to-resist-prompt-injection/)
motivates controlling consequential actions as well as model behavior. Existing SDK guardrails,
MCP/OAuth requirements and OWASP runtime-control work are relevant prior art; the
[primary-source map](../documentation-audit-2026-10-19/SOURCES.md) records applicability and limits.
This evidence does not establish that competitors lack equivalent controls.

Next priorities are independent replay, externally authored transfer tasks, real provider identity
and alert lifecycle, representative deployment reliability and browser/accessibility validation.
The [research roadmap](../../ROADMAP.md) names acceptance evidence for each. The local Phase 8
review is [complete within its scope](../research/PHASE_8_REVIEW_2026-10-19.md), not independent
certification. Historical 5Q coverage remains 6.2%; 5R adds no discharged cells; 5S witness
independence remains unproven.

The [application proposal](PROPOSAL.txt) remains an owner-review draft. Applicant identity,
affiliation, resources, terms and submission are separate decisions. Existing code remains under
its applicable licenses; no acceptance, endorsement or relicensing is implied.

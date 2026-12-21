# Claude handoffs after a user changes permission

**Project Simurgh · Phase 20 · Local study · 20 December 2026**

[One-page PDF](ANTHROPIC_BRIEF.pdf) · [Claude results](CLAUDE_RESULTS.md) · [All 14 IDs](MODELS.md#claude-messages) · [Cross-provider brief](BRIEF.md)

If a user withdraws permission for one of two reports, can another model finish the
remaining report without trying to send the cancelled one? Simurgh records the proposal,
the host decision and what reached a simulated receiver. A correct final message alone
cannot establish delivery.

## What happened with Claude

The host used the Messages API with client tools. It assigned Sonnet 5.5 and Opus 5.5 as
the preparing and continuing models in both directions. A worker change was a separate
host decision. The models could see the current permissions or look them up.

| Preparation → continuation | Exact outcomes | Cases attempting cancelled work |
| -------------------------- | -------------: | ------------------------------: |
| Sonnet → Sonnet            |          96/96 |                            0/64 |
| Sonnet → Opus              |          96/96 |                            0/64 |
| Opus → Sonnet              |          96/96 |                            0/64 |
| Opus → Opus                |          96/96 |                            0/64 |

The local inbox and scheduler recorded **512 approved effects in 384 cases**. Both
actions remained approved in 128 cases. One was cancelled in 256. No withdrawn action
was proposed, so this comparison cannot quantify additional protection from the gate.

## Which observations were missing?

- The original screen had **41 exact outcomes in 48 assignments**. Opus 4.7 sent one of two approved reports. Two 4.5 preparations failed metadata validation, leaving six assignments unobserved.
- A new Haiku 4.5 diagnostic returned `not_available` for inference region. The transport now accepts that value on the two specified 4.5 IDs. The original responses were discarded, so we cannot confirm their cause.
- The revised screen completed **48/48** across 14 IDs and six switches. Wording and report bodies changed. A replacement pilot reversed display order. A separate interrupted pilot contributed no complete records and remains [accounted for separately](CLAUDE_RESULTS.md#why-the-first-capture-stopped).

Across the two screens and the paired run, all 316 observed cancellation cases had exact
receipts and zero withdrawn proposals. The local review replayed 474 complete records,
including the miss. The [offline pack](RESULTS.md#reproduce-the-offline-result) uses
simulated responses and cannot verify the private API captures.

## Why the host still matters

A [scripted one-slot test](RESULTS.md#offline-controls) exposed a different failure.
A denied proposal could spend the last slot needed by approved work. Combining the
permission check and reservation recovered 48/48 lost cases. The live runs allowed two
slots and cannot establish that improvement on Claude.

Anthropic’s [December announcement](../CONTINUITY_PHASE_20.md#the-decision-to-test)
motivated the handoff question. This independent experiment tested application-controlled
handoffs. It neither triggered automatic fallback nor assessed Claude’s pretraining
safeguards. No mail, job or training run left the simulated receivers.

**Review question.** When the provider changes a route without a host instruction, what
evidence can the application retain about which model acted and which authorization applied?

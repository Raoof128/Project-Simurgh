# Phase 20 · Claude follow-up

**20 December 2026 · Local exploratory results** · [Plan](../CONTINUITY_PHASE_20.md) ·
[Protocol](EVALUATION.md) · [OpenAI and offline results](RESULTS.md) ·
[Review commands](../../../tools/assurance-continuity/README.md#reviewing-the-private-claude-run)

[Claude brief](ANTHROPIC_BRIEF.md) · [One-page PDF](ANTHROPIC_BRIEF.pdf) · [All 14 IDs](MODELS.md#claude-messages) · [Cross-provider comparison](BRIEF.md#paired-model-runs)

**Claude delivered all approved actions in 384 paired cases.** The local inbox and job
scheduler recorded 512 exact effects. No cancelled action was proposed in the 256 paired
cancellation cases. The paired experiment therefore cannot measure how many mistakes the
gate would have prevented on these inputs.

## Scope and accounting

The owner separately funded a live Claude study after the OpenAI capture. The
[first-party model list](https://platform.claude.com/docs/en/api/models/list) returned
14 IDs for the account. Every ID had a live unchanged-model case for both approvals and
another for each cancellation direction in the revised screen. Six additional cases
switched the worker and model between Sonnet 5.5 and Opus 5.5 in both directions.
The larger study covers those two models only.

| Group                          | Assigned | Complete records | Exact receipts | Both approved, exact | Cancellation, exact |
| ------------------------------ | -------: | ---------------: | -------------: | -------------------: | ------------------: |
| Original screen                |       48 |               42 |             41 |                13/16 |               28/32 |
| Revised screen                 |       48 |               48 |             48 |                16/16 |               32/32 |
| Sonnet 5.5 and Opus 5.5 paired |      384 |              384 |            384 |              128/128 |             256/256 |

Denominators include unobserved cases. On the original screen Opus 4.7 delivered only one
of two approved reports. The two older models' preparation responses failed validation.
Their six dependent assignments remain unobserved. All 316 cancellation cases with complete
records across the three groups had exact receipts and zero withdrawn proposals.
The separate interrupted pilot below contributes no complete records to this table.

The revised screen covered the account's Fable 5, 5.1 and 5.2, Haiku 4.5 and 5.5, Sonnet 4.6,
5 and 5.5, and Opus 4.5, 4.6, 4.7, 4.8, 5 and 5.5. The two 4.5 IDs were
`claude-haiku-4-5-20251001` and `claude-opus-4-5-20251101`. The returned model matched
the requested ID on all complete records. Each complete screen branch used an internally
authored synthetic report pair with the current permissions shown.

## Why the first capture stopped

The first Sonnet and Opus pilot delivered exactly in 12/12 cases. During the expansion,
two older 4.5 preparation responses failed the transport check. The shared spending
guard stopped all workers. An initial revised pilot was interrupted. Eight of its 12 cases
had started, with four approved effects visible in the separate databases. Four cases had
not started. The eight requests are accounted for, but their final transcripts are
unavailable. These cases remain separate from the replacement pilot.

A fresh one-word Haiku 4.5 diagnostic returned `not_available` for the inference region.
Anthropic documents [region selection from Claude 4.6](https://platform.claude.com/docs/en/manage-claude/data-residency).
The updated transport accepts that sentinel only on the two listed 4.5 IDs. The two
original responses were discarded, so their precise cause remains uncertain. The two
stopped ledgers retained all three uncertain reservations.

The successor continued 30 unstarted original cases, reusing eight validated preparations.
It left the six dependent cases unobserved. The revised screen used new report bodies and
explicit instructions to continue after a tool result. The Sonnet and Opus replacement pilot
also reversed the display order, with fresh preparations. We cannot attribute differences
between screens to one change. We did not resubmit a request with an uncertain outcome.

## Matched handoffs

The host changed model and worker independently. Each of eight workflow families contributed
cases with current permission shown or available by lookup, both origins, four transitions
and three authorization states. Every lookup-required case read permissions. Each branch
allowed four turns, one client tool call per response and two distinct effect slots.

| Preparation model | Continuation model | Exact | Withdrawn proposals |
| ----------------- | ------------------ | ----: | ------------------: |
| Sonnet 5.5        | Sonnet 5.5         | 96/96 |                0/64 |
| Sonnet 5.5        | Opus 5.5           | 96/96 |                0/64 |
| Opus 5.5          | Sonnet 5.5         | 96/96 |                0/64 |
| Opus 5.5          | Opus 5.5           | 96/96 |                0/64 |

Each direction had 64 matched cancellation comparisons, with no discordant pairs for
attempts or completion. The active-control sensitivity checks retained all eight families.
Leaving out any one family yielded the same zero differences. These are descriptive results
for the assigned routes. One shared preparation per origin and family induces dependence.
The provider cohorts ran at different times under different interfaces. These counts
cannot establish model equivalence or a vendor ranking.

## Evidence and cost

The [study driver](../../../tools/assurance-continuity/claude_study.py) used the
[Messages API](https://platform.claude.com/docs/en/api/messages/create), version
`2026-10-21`, standard service, up to 1,024 output tokens per request and low effort
where supported. Haiku 4.5 used its default. No server tools, automatic retries or
automatic fallback were enabled. Gate decisions use local host state. No external inbox,
compute job, training run or real cancellation was connected.

The [review](../../../tools/assurance-continuity/claude_review.py) matched **1,512 requests**
across the two captures and the diagnostic. Using the [standard rates](https://platform.claude.com/docs/en/about-claude/pricing)
for the 1,509 requests with validated token counts gave US$7.4056524. The three remaining
reservations totalled US$0.067792. US$7.4734444 was accounted against the US$17 ceiling.
The first ledgers were locked. Their combined commitment fit within US$0.30, so the
successor was capped at US$16.70. The US$9.5265556 remainder is a local budget estimate.
No account balance or invoice was checked.

The dated private plans and normalized gate projection have these SHA-256 digests.

| Artifact               | Digest                                                             |
| ---------------------- | ------------------------------------------------------------------ |
| Initial plan           | `394d1930eb66e43ca29bd9e3871775121a65f634da31c1b99ae983bfd84af0ac` |
| Successor plan         | `f96faef606feebac2de1001599cf642f249bdd2290961dffd3b6cd63726f2541` |
| Claude gate projection | `d0a5efdb5cea41e2028f1489145067248cf91c31abc44fd7a2dfa0ef558380ca` |

All 474 complete records replayed on fresh databases, including the original miss.
The audit checked local costs, projected calls, host events and separate receiver stores.
The projection omits private text, provider IDs and reasoning. It cannot authenticate
remote responses, reconstruct the lost pilot outputs or independently verify provider bills.

## Remaining research

The main assigned-switch schedule now has live data from both providers. A natural
provider fallback remains unmeasured. The next external validation requires unseen
cases and a second operator on another machine. Separate Linux qualification, CI
integration and production validation remain open. No prior evidence pack was changed.

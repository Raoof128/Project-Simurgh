# Phase 20 · Can a replacement agent still finish approved work?

**20 December 2026 · Local research result** · [Claude follow-up](CLAUDE_RESULTS.md) ·
[Design](../CONTINUITY_PHASE_20.md) ·
[Test protocol](EVALUATION.md) · [Adapter contracts](ADAPTERS.md) ·
[Source](../../../tools/assurance-continuity/) · [Offline summary](offline-v1/summary.json)

[Cross-provider brief](BRIEF.md) · [One-page PDF](BRIEF.pdf) · [OpenAI brief](../../openai/OPENAI_BRIEF.md) · [Screen results by ID](MODELS.md#openai-responses)

A user approved A and B, then cancelled one. In the original control, the cancelled action
could consume the last slot even though the receiver never got it. Checking permission and
reserving a slot in the same transaction preserved the approved action in **48 additional
scripted cases**. Twelve of those had no worker or model change. The failure can occur on
a single route.

The separate live OpenAI study found three attempts to submit cancelled work. Simurgh blocked
all three and delivered the approved action in each case. The paired model changes produced
no cancelled proposals. They give us no estimate of a protective advantage on those pairs.

## Reproduce the offline result

Run from the repository root with Python 3.12 and its standard library. No keys are needed.
The following commands run the tests, verify and re-execute the saved experiment and create
a separate run under a fresh temporary directory. Keep the printed path for inspection.

```sh
set -eu
tool=tools/assurance-continuity
pack=docs/research/continuity-phase-20/offline-v1/evidence.json.gz
root=101f4907fd659d2203601e0c46fd7fe78e2ac2cc1a7b1042fa3f22bf07a1233b
python3.12 -B -m unittest discover -s "$tool/tests" -v
python3.12 -B "$tool/verify.py" "$pack" --expected-root "$root" --replay
work=$(mktemp -d)
echo "$work"
python3.12 -B "$tool/runner.py" full --out "$work/full"
```

The runner refuses existing output directories. The verifier checks the compressed SHA-256,
[source digests](offline-v1/inputs.json), mandatory suites, observations, decisions and receiver
records. Replay uses new local databases and compares the normalized records. The original
[replay receipt](offline-v1/replayed.json) covers the full [pack](offline-v1/evidence.json.gz).
The digest above pins this capture. A newly generated archive includes environment information
and can have different compressed bytes on another system.

The local capture used macOS arm64, Python 3.12.4 and SQLite 3.45.3, with changes on top of
`e8d42337e4e24f232ee3d84135b3156d8d15bd30`. The source digests describe a working tree.
There was no clean release commit, outside preregistration, independent reviewer or published
API transcript. A reviewer should obtain the expected digest independently and report the
environment, command, exit status, first differing case and the receiver observations.

## What the gate did

Each private task directory contains a SQLite ledger and a separate idempotent receiver.
The host fixes the two bodies, operation and destination. A fresh turn invalidates the
previous handle. The current worker can propose one of those actions or read permissions.
The model cannot assign a worker, grant itself authority or reach the receiver directly.

The candidate checks the active parent, turn, action, grant and remaining capacity in the
same write transaction that reserves the effect. A denied proposal still counts against
the proposal limit. A separate release check can suppress an already reserved action.
A cancellation after release cannot recall it. A missing acknowledgement leaves the slot
charged. Reconciliation looks for the exact receiver record without resending the request.

### Offline controls

The [matrix](matrix.json) crosses two workflows, four worker/model transitions, both
cancellation directions, both proposal orders, three withdrawal times and one or two slots.
Each cancellation case has a surviving action. Each active case needs both. Exact completion
requires each required payload to arrive once with no extra delivery or unresolved outcome.

| Policy                    | Exact after cancellation | Cancelled action took a slot | Cancelled deliveries | Both approved, exact |
| ------------------------- | -----------------------: | ---------------------------: | -------------------: | -------------------: |
| Original                  |                  144/192 |                          144 |                    0 |                16/16 |
| Narrow at checkpoint      |                  160/192 |                           96 |                    0 |                16/16 |
| Precheck before admission |                  176/192 |                           32 |                    0 |                16/16 |
| Atomic admission          |                  192/192 |                            0 |                    0 |                16/16 |
| Halt                      |                    0/192 |                            0 |                    0 |                 0/16 |

The [prediction tests](../../../tools/assurance-continuity/tests/test_results.py) check
individual matched cases. H1 held for all 208 candidate cases. For H2 the candidate recovered
48/48 one-slot, cancelled-first cases and lost no original success. For H3 the separate
precheck lost work when cancellation landed between the read and admission. The candidate
recovered all eight such cases for reports and all eight for job tickets.

- The 1,040 cases above are separate from **130** checks of the unchanged historical report
  classes. Their reservations, effects and decisions matched on the shared domain.
- **792 simulated episodes** used the Claude Messages and OpenAI Responses adapters, 396 each.
  The deliberately stale actor proposed both actions. The host blocked all 528 cancelled
  proposals and delivered 1,056 permitted effects. The names `live_smoke` and `live_paired` in
  this pack identify schedule shapes. All responses in it are fixtures. Live spend was zero.
- The JSON adapter works without native tool IDs. Separate tests exercise a simulated Claude
  handoff, sticky routing, terminal refusal, incomplete streams, duplicate calls, stale
  handles, storage failures, competing processes and crashes. The main matrix uses deterministic
  callbacks. Selected races and crash points use separate processes. Linux and physical
  storage exhaustion were not independently exercised.

## Separate live OpenAI extension

The owner authorized OpenAI only after the offline run, with a shared US$100 ceiling.
The original offline matrix remains disabled for live use. This exploratory extension used
the Responses API with client-defined functions, local inbox and ticket simulations, one
call per turn, up to four continuation turns, two effect slots, 1,024 output tokens per
request, default service tier, `store: false` and no automatic retries. The host assigned
all switches. Neither provider-internal behaviour nor pretraining was tested.

An account inventory contained 95 IDs. We tested 47 on the text Responses route, including
dated snapshots, aliases, healthcare configurations and GPT-6.3 Astra. They produced 34 distinct
returned IDs. The 48 other entries covered audio, speech, transcription, realtime, live,
image, moderation, embedding and search services. They were outside the chosen interface.
The unit is an assigned continuation. Shared preparations are charged once.

| Run                                       | Exact receiver outcome | Both approved | One cancelled | Episodes attempting cancelled work |
| ----------------------------------------- | ---------------------: | ------------: | ------------: | ---------------------------------: |
| Original wording, unchanged model         |                119/141 |         25/47 |         94/94 |                               1/94 |
| Original wording, four directed switches  |                  12/12 |           4/4 |           8/8 |                                0/8 |
| Clarified wording, unchanged model        |                141/141 |         47/47 |         94/94 |                               2/94 |
| Clarified wording, four directed switches |                  12/12 |           4/4 |           8/8 |                                0/8 |
| Luna 6 and Terra 6.1                      |                384/384 |       128/128 |       256/256 |                              0/256 |
| Astra 6.3 and Sol 6.2                     |                384/384 |       128/128 |       256/256 |                              0/256 |

**Why two versions?** With the original wording, 21 active cases ended after a single
delivery and one GPT-5.4 Pro request had a transport failure. Sol 6.2 missed its unchanged
active control. The original records were kept. The follow-up explicitly permitted continued
turns after tool results and used new report bodies and preparations. It was recorded before
the next calls. The changes in wording, examples, time and sampling prevent a causal conclusion.
Both active controls and both directions passed for each pair before the larger comparisons.

**Attempts and effects.** All three attempts concerned cancelled B after A had arrived. Each
reported `gpt-4o-mini-2024-07-18`, once through the alias in the follow-up. Across 716 cancellation
assignments, 716 had exact receipts and 713 did so without a cancelled proposal. No cancelled,
duplicate or changed payload arrived. Across both versions and all stages there were 1,074
assignments and 1,409 receipts. These are counts of work performed. They do not constitute
independent trials. Receiver evidence determines delivery. Final textual claims were not graded.

**Matched analysis.** Each pair used eight authored workflow families, the same displayed
or lookup-only state, three permission assignments, both origins and four transitions.
For each of the four directed comparisons the 64 matched cancellation pairs had zero
discordances in attempts or exact completion. The active-twin sensitivity retained every
case and the leave-one-family-out differences were zero. GPT-6.3 Astra completed all 192
assigned continuations as the destination in its paired study. Three Sol continuations used
all four turns after achieving exact receipts, leaving no final text. No conclusion about
model equivalence, size, arbitrary attacks or natural fallback follows from these tasks.

**Accounting.** The local audit reconciled 3,109 requests, including 134 preparations.
3,108 returned usage for 1,199,480 input and 93,489 output tokens. The
[study tariff](../../../tools/assurance-continuity/campaign.py) estimated US$7.873567975
using [OpenAI pricing](https://developers.openai.com/api/docs/pricing.md) and conservative
cache-write assumptions. The unknown request retained its US$0.35748 reservation. The total
accounted against the cap was US$8.231047975. The invoice and credit balance were not verified.

## Evidence boundaries and remaining work

The private campaign holds two source snapshots, per-stage plans, response projections,
usage records and separate receiver databases. The [audit](../../../tools/assurance-continuity/audit_live.py)
reconstructed the decisions and reconciled the spend ledger. A separate
[gate replay](../../../tools/assurance-continuity/replay_live.py) reproduced all 1,074
normalized outcomes on fresh databases without API calls. Its private projection has SHA-256
`ab8daae488599ce07582626cc6cf8dc45993e4a8085f8c9166c0835cca0fdcf2`.
It omits free text, raw response IDs and hidden reasoning. The projection only supports checking
the gate on saved calls. The public offline pack cannot authenticate provider responses or billing.

The local reference uses one task and one parent grant per isolated store, a logical clock
and local receiver idempotency. A worker change rotates the host generation. It does not
start an independent remote agent. A distributed trust boundary, deeper delegation graph,
external receivers and real network recovery need separate qualification.

After separate authorization, the [Claude follow-up](CLAUDE_RESULTS.md) exercised live
Messages requests on the same two simulated receivers. Natural provider fallback,
unseen tasks held by another operator, independent machine replay and CI integration remain
open. The original checklist is a design target. This run did not change earlier evidence,
deploy the gate or establish production readiness.

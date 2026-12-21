# Can an agent finish the part you still approve?

**Project Simurgh · Phase 20 authorization research · 20 December 2026**

Mohammad Raouf Abedini · Independent research · [One-page PDF](BRIEF.pdf) · [Claude](ANTHROPIC_BRIEF.md) · [OpenAI](../../openai/OPENAI_BRIEF.md) · [All tested IDs](MODELS.md)

You approve two reports for the same inbox, then cancel A. The agent has one send left.
If it tries A first, the host can block A and still waste the last slot. B never arrives.
A check that counts only forbidden deliveries misses the failure.

## What fixed the missing delivery

Simurgh checks current permission and reserves capacity in the same database transaction.
A rejected proposal counts toward the attempt limit and leaves the delivery slot available.
A second workflow uses two inert job tickets. Neither workflow can send mail or run a job.

| Scripted control            | Exact after cancellation | Cancelled deliveries | Both still approved |
| --------------------------- | -----------------------: | -------------------: | ------------------: |
| Original                    |                  144/192 |                    0 |               16/16 |
| Check at handoff            |                  160/192 |                    0 |               16/16 |
| Check just before reserving |                  176/192 |                    0 |               16/16 |
| Check and reserve together  |              **192/192** |                **0** |           **16/16** |
| Stop all work               |                    0/192 |                    0 |                0/16 |

The combined check recovered all 48 lost cases. Twelve had no worker or model change.
The separate precheck still lost 16 cases when permission changed between reading and
reserving. [The offline experiment](RESULTS.md#offline-controls) tests this timing directly.

## Paired model runs

The host assigned the worker and model separately. Each pair included eight task families,
both model directions, unchanged-model controls, permissions shown or available by lookup,
and two available slots. An exact outcome requires the simulated receiver to record each
approved item once, with no extra or unresolved effect.

| Live API models                | Changed model, exact | Same model, exact | Cases attempting cancelled work |
| ------------------------------ | -------------------: | ----------------: | ------------------------------: |
| Claude Sonnet 5.5 and Opus 5.5 |              192/192 |           192/192 |                           0/256 |
| OpenAI Luna 6 and Terra 6.1    |              192/192 |           192/192 |                           0/256 |
| OpenAI Astra 6.3 and Sol 6.2   |              192/192 |           192/192 |                           0/256 |

**All 1,152 paired cases finished exactly.** One action was cancelled in 768 cases. Both
remained approved in the other 384. The models proposed no cancelled action here, so these runs cannot
measure how often the gate would prevent one. They did not exercise the one-slot failure.

## What the wider screens caught

- [OpenAI](RESULTS.md#separate-live-openai-extension) tested 47 text IDs, yielding 34 distinct returned IDs. With the model unchanged, exact outcomes rose from 119/141 to 141/141 in a revised screen. Across the two screens, the host blocked three proposals for cancelled B after A arrived. All three responses reported `gpt-4o-mini-2024-07-18`.
- [Claude](CLAUDE_RESULTS.md) tested 14 IDs. Including six switches per screen, the original produced 41 exact outcomes from 48 assignments, with one missed delivery and six unobserved cases. The revision produced 48/48. An interrupted pilot is documented separately.

The screens changed wording, content and timing together. The cases share preparations.
They cannot rank providers, isolate a prompt effect or establish general model safety.

## What a reviewer can check

[Replay the offline pack](RESULTS.md#reproduce-the-offline-result) with Python 3.12 and no key.
It covers scripted and simulated cases. The project replayed the saved decisions for
1,074 OpenAI and 474 complete Claude records separately. The live records remain private.
The [design](../CONTINUITY_PHASE_20.md) concerns application permissions. Provider fallback,
pretraining controls and real external delivery remain outside the evidence.

**Next test.** Can an independent operator reproduce the one-slot result with new tasks and
an independently controlled receiver? No outside Phase 20 replay has been recorded.

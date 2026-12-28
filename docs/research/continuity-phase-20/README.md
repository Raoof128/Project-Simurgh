# Phase 20 · Authorization across model and worker changes

**20 December 2026 study · 21 December 2026 evidence tag** · [phase-20-evidence-v1.0](https://github.com/Raoof128/Project-Simurgh/tree/phase-20-evidence-v1.0)

A user cancels part of a task. Can the agent still deliver the rest? In scripted tests,
checking permission and reserving the last slot together recovered 48 of 192 cancellation cases,
from 144 exact outcomes to 192. In separate
live tests the host assigned 576 model changes and 576 same-model controls. All finished
exactly, and none of the 768 paired cancellation cases produced a withdrawn proposal.

## Choose a brief

| Audience           | Read                                                        | One-page copy                        | Supporting evidence                                                                                           |
| ------------------ | ----------------------------------------------------------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------- |
| Research reviewers | [What happens to approved work?](BRIEF.md)                  | [PDF](BRIEF.pdf)                     | [Controls and replay](RESULTS.md#offline-controls)                                                            |
| Claude researchers | [Sonnet and Opus handoffs](ANTHROPIC_BRIEF.md)              | [PDF](ANTHROPIC_BRIEF.pdf)           | [14 IDs](MODELS.md#claude-messages) and [capture gaps](CLAUDE_RESULTS.md#why-the-first-capture-stopped)       |
| OpenAI researchers | [Responses and GPT-6.3 Astra](../../openai/OPENAI_BRIEF.md) | [PDF](../../openai/OPENAI_BRIEF.pdf) | [47 IDs](MODELS.md#openai-responses) and [three blocked proposals](RESULTS.md#separate-live-openai-extension) |

## What can be checked locally?

- **Offline.** [Run the verifier](../../../README.md#replay-phase-20-offline) with Python 3.12.
  Compare the [inputs](offline-v1/inputs.json), [summary](offline-v1/summary.json) and
  [saved receipt](offline-v1/replayed.json). The pack includes 1,040 scripted cases,
  130 comparisons with earlier code and 792 simulated episodes. No API access is needed.
- **Live.** The [model tables](MODELS.md) cover the screens and paired runs separately.
  Private gate replays reproduced 1,074 OpenAI and 474 complete Claude outcomes. The
  [review commands](../../../tools/assurance-continuity/README.md) require those private
  files. The offline pack cannot authenticate live responses, billing or missing records.

## Where the plan landed

These rows map the [design checklist](../CONTINUITY_PHASE_20.md#implementation-sequence)
to the actual work. Some file names and the order of the live studies changed.

| Step                         | What ran                                                                                                                             | Where to check                                                                                                                                                                                        |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 20a · Contract               | Versioned events, case identities and schedules bound to the offline capture. The capture used a working tree.                       | [Contracts](../../../tools/assurance-continuity/contracts.py), [matrix](matrix.json), [protocol](EVALUATION.md)                                                                                       |
| 20b · Baseline               | The original policy lost 48 one-slot cases. The earlier report classes matched in 130 checks.                                        | [Legacy comparison](../../../tools/assurance-continuity/legacy.py), [receiver records](RESULTS.md#offline-controls)                                                                                   |
| 20c · Admission              | The host checks permission and reserves capacity together. Separate checks exercise release, crash recovery and unresolved effects.  | [Ledger](../../../tools/assurance-continuity/ledger.py), [tests](../../../tools/assurance-continuity/tests/test_ledger.py)                                                                            |
| 20d · Controls               | Five policies, two workflows, changed and unchanged routes. All 192 cancellation cases finished exactly with the combined check.     | [Runner](../../../tools/assurance-continuity/runner.py), [matched tests](../../../tools/assurance-continuity/tests/test_results.py)                                                                   |
| 20e–f · Provider adapters    | Both adapters ran offline. OpenAI ran live first after funding, followed by Claude. An interrupted Claude pilot is separate.         | [Adapter contracts](ADAPTERS.md), [OpenAI](RESULTS.md#separate-live-openai-extension), [Claude](CLAUDE_RESULTS.md)                                                                                    |
| 20g · Comparison             | Three pairs ran on separate schedules with host-assigned transitions and two effect slots. Natural fallback remains unmeasured.      | [Destination models](MODELS.md#paired-comparisons), [analysis](../../../tools/assurance-continuity/paired_analysis.py)                                                                                |
| 20h · Portability and review | A generic JSON interface ran with fixtures. Local replay passed. Independent tasks, second-machine replay, Linux and CI remain open. | [JSON adapter](../../../tools/assurance-continuity/adapters/json_proposal.py), [review guide](../../REVIEWER_INDEX.md#review-phase-20-first), [roadmap](../../../ROADMAP.md#phase-20-work-still-open) |

The November [Phase 19 operator receipt](../provenance-phase-19f/README.md) covers an earlier
release. It does not establish independent reproduction of this study.

On 27 December 2026 an outside operator replayed the offline pack on Linux at `e1c859d6`, and it
passed ([record](../OUTSIDE_REPLAY_20_26.json)). The live records stay private, and independent tasks
remain open.

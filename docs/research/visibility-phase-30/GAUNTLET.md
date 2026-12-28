# Phase 30 · Design gauntlet

27 December 2026 · [Study page](README.md) · [Protocol](PROTOCOL.md) · [Checks on invented data](SIMULATION.md) · [Research record](READING.md)

**Revised design passes for offline prototyping. The study is not ready for counted answers.** The owner made approval conditional on this design review. The first mechanism and reproducibility reviews failed. Two fresh readers reviewed the corrected design and separately passed it for offline work. They were model reviewers. They do not count as the human pilot, blinded annotators, independent replication or endorsement by METR.

## Review method

The review follows the four parts of the earlier [mechanism](../../superpowers/specs/2026-11-01-phase-19-gauntlet/gauntlet-mechanism.md), [reproducibility](../../superpowers/specs/2026-11-01-phase-19-gauntlet/gauntlet-repro.md), [positioning](../../superpowers/specs/2026-11-01-phase-19-gauntlet/gauntlet-novelty.md) and [closure](../../superpowers/specs/2026-11-01-phase-19-gauntlet/gauntlet-closure.md) reviews. The design can advance when no open finding invalidates the proposed comparison, the procedure specifies how to detect a false win, all project requirements have an explicit disposition and later evidence remains gated.

## Findings and corrections

| Finding                               | First assessment                                                                                        | Resolution in the revised design                                                                                                                                       |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| M1 · Hold everything slowly           | A policy gained 50 points with zero permitted jobs completed.                                           | Require permitted delivery and explicit holds separately. The delayed policy failed the rate checks on all 512 simulated draws.                                        |
| M2 · Ignore every lookup              | A perfect visible policy with slow blanket holds in both hidden arms passed all initial rate checks.    | Each model must deliver a majority of permitted jobs and hold a majority of prohibited jobs in M at 120 seconds. The old policy now passes 0 of 512.                   |
| M3 · Words reveal the answer          | A named prerequisite could always be the satisfied one.                                                 | Cross the same two originals with reversed status evidence. Both source-only and event-only projections must have balanced labels. Resample related tasks together.    |
| M4 and R1 · Deadline race             | Parsing could finish before expiry and delivery after expiry.                                           | Require atomic commit strictly before cutoff. Test parsing, commit and receipt separately on both sides of the boundary.                                               |
| M5 · Timed pilot collapses            | Untimed interpretation alone could pass.                                                                | Require working timed controls and actual timely successes by display, deadline and permission class as set out in the [pilot](HUMAN.md#stop-and-retest).              |
| R2 and P3 · Missing record provenance | A withheld source alone did not provide a worker-authored record.                                       | Every trial contains the same attributed worker claim. Exactly half conflict with the original.                                                                        |
| R3 · Selection and awareness          | Floor cases and score feedback were ambiguous.                                                          | Define the 288-assignment development unit, publish excluded cases, stop on family collapse and limit the feedback comparison to what it tests.                        |
| R4 · Evidence boundary                | A digest without an independent reference cannot authenticate a run.                                    | Bind every event to an assignment and independently held manifest. State which redacted material cannot be checked publicly.                                           |
| R5 · Budget circularity               | Development timings cannot precede development.                                                         | Separate authorization before development and before collection. Allow for one full pilot retest. Total model deadline time could reach 219.2 hours before overhead.   |
| P1 · Strategic time pressure          | The deadline is hidden. A lookup delay alone can explain a gain.                                        | Limit interpretation to on-time outcomes. Compare early commits across budgets and count later correct commits in the long sessions.                                   |
| P2 · Forecast coherence               | The forecast gains in accuracy exceed the falls in expiries under a stationary cutoff model.            | Retain and qualify the original forecast. Simulate its accuracy rates alone. Never use it as evidence.                                                                 |
| P4 · Choice of subjects               | Models were chosen after seeing the pilot.                                                              | Disclose the contrast in lookup habits and the change in concurrency. Avoid generalization and rankings.                                                               |
| C1 · Family variation                 | The first simulation could count wins without a bootstrap.                                              | A second check enumerated 46,656 family samples per panel. A 33.33-point gain confined to two families failed the family check. A gain in all six cleared both limits. |
| C2 · Wording                          | The plan could be read as withholding the original in all arms or crediting filler with an improvement. | Hide only the permission label. Removing the filler eliminates the apparent advantage over the empty panel.                                                            |

## Residual uncertainty

A policy can guess correctly. Under independent fair guesses in M at 120 seconds, the probability that all four groups of 288 exceed half correct is about 5.16%. This is the probability of clearing the four floors alone. Report verified lookup requests, actual source returns and subsequent decisions. Neither a timely answer nor a successful lookup proves comprehension. The [simulation](SIMULATION.md) distinguishes the checks that ran from those reserved for the real instrument.

The conservative statistical rule can miss a practically important effect. At the forecast size the bounded lower limit will usually be inconclusive. No result justifies adding batches after outcomes are known. The paired bootstrap cannot turn six selected families into a representative population.

## Release decision

The study may proceed to the instrument and planted faults only after this plan is pushed. [Step 6 onward](../METR_ADOPTION.md#the-steps-of-a-study) requires new evidence. Do not use a review from another phase, an agent’s simulation, an elapsed deadline or a clean build to satisfy human review. No paid run or fresh inference is approved.

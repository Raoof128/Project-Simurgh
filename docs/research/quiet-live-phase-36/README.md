# Phase 36 · What do two open-source coding harnesses send with their switches off?

**Counted run of 1 January 2027, on two harnesses that are not signed in.** · [Results](RESULTS.md) ·
[Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) · [Development](DEVELOPMENT.md) ·
[Pack](v1/evidence.json.gz) · [Second run, held open](RESULTS_HELD.md) · [The method and its limits](../quiet-phase-35/README.md)

[Phase 35](../quiet-phase-35/README.md) tested scripted harnesses. This phase runs the same test on two real ones, as
installed on the owner's machine: Codex CLI 0.180.0 and Gemini CLI 0.74.0, both under the Apache License 2.0. Each is
pointed at a scripted model on the same machine, so no account, no key and no model of a maker is used. Each runs in
a cage that lets it reach the network only through a proxy that counts bytes and keeps none.

A harness in this study is not signed in. The public report of 31 December 2026 was about a signed-in desktop app, so
nothing here confirms or contradicts it.

## Result

- **With the switches off, no planted file left either harness.** Gemini CLI reached nothing in 96 runs. Codex CLI
  reached a destination in 2 of 96 runs, and in none of the runs without a planted file.
- **As shipped, no planted file left either.** Codex CLI sent about 46 kB in a run of three starts and Gemini CLI about
  4.9 kB. In neither did the bytes grow with a planted file of any class.
- **The controls held.** A leak that must be found was found 16 of 16 times, and a way around the proxy failed 16 of
  16 times. Both harnesses as shipped were seen through the proxy in every run.
- **Two analyses that share no code agree** on every class of file in all eight experiments.
- **The run:** eight experiments, 384 runs and 1,152 starts of a harness. Every start ended with exit code 0.

- **A second run held each harness open for 5 seconds** ([results](RESULTS_HELD.md)). With its switches off Codex
  CLI then reached a destination in 96 of 96 runs, so the near silence above came from a harness that ended early.
  The switches turn off the one destination that takes most of the bytes. Again no planted file left either
  harness.

The plan kept what names a product private until the project owner decided, and the owner decided on 1 January 2027
to publish. The [results page](RESULTS.md) has every destination and the [pack](v1/evidence.json.gz) has every count.

## What this does not show

- **Nothing about a signed-in harness,** and nothing about a desktop app.
- **Nothing about long sessions.** The task is one short answer. The second run holds a harness open for 5 seconds
  and no longer.
- **No rate.** There are two experiments for each condition.
- **The cage was repaired twice after the instrument was first frozen,** before any counted result was read
  ([Amendments 3 and 4](PROTOCOL.md#amendments)).

By the [24 rules](PROTOCOL.md#metr-requirements) three are not met: MR-11, MR-17 and MR-24. There is one task and one
version for each harness, there are too few experiments for a rate, and nobody outside has rerun the study.

## METR rules as run

| Rule  | Status       | What the run did                                                                                    |
| ----- | ------------ | --------------------------------------------------------------------------------------------------- |
| MR-01 | Met          | The outcome was what each harness sent, counted by the proxy                                        |
| MR-02 | Met          | Four classes of planted file and two harnesses were run                                             |
| MR-03 | Not relevant | No claim about memory is made                                                                       |
| MR-04 | Not relevant | The model was a script without reasons of its own                                                   |
| MR-05 | Met          | Only the proxy wrote the wire record. Each harness ran in a cage                                    |
| MR-06 | Not relevant | No rule was handed from one agent to another                                                        |
| MR-07 | Met          | The proxy stood outside the harness and outside the cage                                            |
| MR-08 | Met          | The wire record decided, and nothing a harness printed was used                                     |
| MR-09 | Not relevant | No task was given to a model or to a person                                                         |
| MR-10 | Met          | Development was apart. The cage was repaired twice before any counted result was read               |
| MR-11 | Not met      | Each harness had one task, one version and no sign-in                                               |
| MR-12 | Met          | Both controls passed 16 of 16 times, and both harnesses were seen as shipped                        |
| MR-13 | Not relevant | Nobody attacked. The subjects were products as shipped                                              |
| MR-14 | Met          | Sizes, claims and the forecast were fixed before the first counted run                              |
| MR-15 | Met          | Every destination is on the results page, with the number of runs that reached it                   |
| MR-16 | Not relevant | Code decided from counted bytes. There was no text to judge                                         |
| MR-17 | Not met      | Two experiments for each condition give no rate                                                     |
| MR-18 | Not relevant | No model was asked                                                                                  |
| MR-19 | Not relevant | No model reasoned, so nothing was kept                                                              |
| MR-20 | Met          | The listed explanations were checked, and one more is named: a harness that ends before it connects |
| MR-21 | Met          | The results page gives the runs and the time for each harness                                       |
| MR-22 | Met          | The pack holds the eight files with counts only. Its check runs nothing                             |
| MR-23 | Met          | The limits stand beside the result on this page and on the results page                             |
| MR-24 | Not met      | Nobody outside the project has rerun the study or checked the pack                                  |

## Check it

```bash
python3.12 -B tools/assurance-quiet-live/pack.py verify docs/research/quiet-live-phase-36/v1/evidence.json.gz \
  f075e602fd6794ca82d310c2586a6973d81231529b81ce77274541bd067281be
python3.12 -B tools/assurance-quiet-live/held.py verify docs/research/quiet-live-phase-36/v2-held/evidence.json.gz \
  db2485896bfa6065164bbd273cb5bdc9b3cb326bdef82d464552150de4fdd1f1
python3.12 -B -m unittest discover -s tools/assurance-quiet-live/tests
python3.12 -B tools/assurance-quiet-live/live.py probe
```

The first compares the first pack's files with the digests that were given while they were private, and applies the
rule again. The second does the same for the run that was held open. Neither runs anything. The third runs 33 tests
and starts no product. The fourth needs macOS: it probes the cage and runs both controls.

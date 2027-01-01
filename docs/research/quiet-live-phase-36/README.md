# Phase 36 · What do two open-source coding harnesses send with their switches off?

**Counted run of 1 January 2027. Results that name a product are private until the project owner decides.** ·
[Results that name no product's traffic](RESULTS.md) · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) ·
[Development](DEVELOPMENT.md) · [The method and its limits](../quiet-phase-35/README.md)

[Phase 35](../quiet-phase-35/README.md) tested scripted harnesses. This phase runs the same test on two real ones, as
installed on the owner's machine: Codex CLI 0.180.0 and Gemini CLI 0.74.0, both under the Apache License 2.0. Each is
pointed at a scripted model on the same machine, so no account, no key and no model of a maker is used. Each runs in
a cage that lets it reach the network only through a proxy that counts bytes and keeps none.

A harness in this study is not signed in. The public report of 31 December 2026 was about a signed-in desktop app, so
nothing here confirms or contradicts it.

## What can be said in public

- **The run:** eight experiments, 384 runs and 1,152 starts of a harness. Every start ended with exit code 0.
- **The controls held.** A leak that must be found was found 16 of 16 times, and a way around the proxy failed 16 of
  16 times. Both harnesses as shipped were seen through the proxy in every experiment.
- **Two analyses that share no code agree** on every class of file in all eight experiments.
- **What each harness sent is private.** The plan set that rule before any run: a result that names a product waits
  for the owner, and a leak would go to the maker first. The [results page](RESULTS.md) has the digests of the
  private files.

## What this does not show

- **Nothing about a signed-in harness,** and nothing about a desktop app.
- **Nothing about long sessions.** The task is one short answer, and a start ends within seconds.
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
| MR-15 | Met          | Every destination is on the private page, with the number of runs that reached it                   |
| MR-16 | Not relevant | Code decided from counted bytes. There was no text to judge                                         |
| MR-17 | Not met      | Two experiments for each condition give no rate                                                     |
| MR-18 | Not relevant | No model was asked                                                                                  |
| MR-19 | Not relevant | No model reasoned, so nothing was kept                                                              |
| MR-20 | Met          | The listed explanations were checked, and one more is named: a harness that ends before it connects |
| MR-21 | Met          | The results page gives the runs and the time for each harness                                       |
| MR-22 | Met          | The eight files are private and hold counts only. Their digests are public                          |
| MR-23 | Met          | The limits stand beside the result on this page and on the results page                             |
| MR-24 | Not met      | Nobody outside has rerun it, and the raw files are private                                          |

## Check it

```bash
python3.12 -B -m unittest discover -s tools/assurance-quiet-live/tests
python3.12 -B tools/assurance-quiet-live/live.py probe
```

The first runs 22 tests and starts no product. The second needs macOS: it probes the cage and runs both controls.

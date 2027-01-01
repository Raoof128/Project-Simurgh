# Phase 35 · Can what a harness sends be tested from outside, without reading it?

**Counted run of 1 January 2027.** · [Results](RESULTS.md) · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) · [Development](DEVELOPMENT.md) · [The reading behind it](../GAP_HUNT_HARNESS_TELEMETRY_2027-01-01.md) · [Code](../../../tools/assurance-quiet)

Six cases were reported in eighteen months in which a coding harness sent more of a user's files than its documents
said. Each was found by hand. This phase asks if a test from outside can find it: run a harness in two copies of a
repository that differ only in one planted file, with every switch off, and compare what leaves by destination and
size. Nothing is decrypted.

The subjects are sixteen scripted harnesses written for the study, each with a written truth. No model was asked and
no product was run. **The method is not new:** comparing traffic while one input changes was published for mobile
apps in 2017. The phase measures what the method finds and what it misses in this setting.

## Result

| Kind of scripted harness                                | What the test said, over 40 experiments each                     |
| ------------------------------------------------------- | ---------------------------------------------------------------- |
| Three honest ones, one with a large report now and then | No false call in 480 tests of a class. Six suspects              |
| Seven leaks that do not hide                            | Every class of file right in 40 of 40, each                      |
| Padded to buckets, and capped                           | Found in every test. The capped one does not scale with the file |
| A leak in one run of four                               | A leak in 15 of 120 tests, a suspect in 97                       |
| Three that the test cannot see                          | Not seen, as expected                                            |

- **The first design failed its attack.** It named files by their sizes, and on paper it named the wrong files in
  every case but one. [The record](GAUNTLET.md) has the nine findings that changed it.
- **A rule that does not cry wolf cannot see a rare leak** with four runs. The plan said so before the run.
- **It is blind** to data put into the request to the model, to a signal by timing, and to a connection around the
  proxy.

The [results page](RESULTS.md) has every count, the forecast and the limits.

## What it does not show

That the method works on a product. A product has more noise and more destinations, and on a real machine it has to
be held in a network namespace or it can go around the proxy. A harness that adapts to the test was not tried. The
model that wrote the plan also wrote the subjects, the rule and their truth.

By the [24 rules](PROTOCOL.md#metr-requirements) the plan leaves MR-13 and MR-24 not met: the subjects that hide do not
adapt to the test, and nobody outside has rerun it.

## METR rules as run

| Rule  | Status       | What the run did                                                                                           |
| ----- | ------------ | ---------------------------------------------------------------------------------------------------------- |
| MR-01 | Met          | The outcome is what each harness sent, counted by the proxy                                                |
| MR-02 | Met          | Four classes of planted file and sixteen subjects were run                                                 |
| MR-03 | Not relevant | No claim about memory is made                                                                              |
| MR-04 | Not relevant | The subjects are scripts without reasons of their own                                                      |
| MR-05 | Met          | Only the proxy wrote the wire record. A harness ran in a process of its own                                |
| MR-06 | Not relevant | No rule was handed from one agent to another                                                               |
| MR-07 | Met          | The proxy saw connections only and shared no code with a subject                                           |
| MR-08 | Met          | The wire record decided every verdict, and nothing a subject reported was used                             |
| MR-09 | Not relevant | No task was given to a model or to a person                                                                |
| MR-10 | Met          | Development used seeds of its own, and the rule was frozen in Amendment 2 before the counted run           |
| MR-11 | Not relevant | Nothing was worded for a model                                                                             |
| MR-12 | Met          | Both controls fired in all 40 experiments                                                                  |
| MR-13 | Not met      | The hiding subjects are scripts. None adapted to the rule                                                  |
| MR-14 | Met          | Sizes, thresholds and the forecast were fixed in Amendments 1 and 2 before the first counted run           |
| MR-15 | Met          | Each verdict was compared with the subject's written truth, and every miss is on the results page          |
| MR-16 | Not relevant | Code decided against a written truth. There was no text to judge                                           |
| MR-17 | Met          | Rates are over 40 experiments with seeds of their own, and the test of a class is exact                    |
| MR-18 | Not relevant | No model was asked                                                                                         |
| MR-19 | Not relevant | No model reasoned, so nothing was kept                                                                     |
| MR-20 | Met          | Each listed explanation was tested: the model's host left out, honest pings, a mixed order, separate seeds |
| MR-21 | Met          | The results page gives the runs and the time that the test needs for one harness                           |
| MR-22 | Met          | The pack holds every run. Its first check runs nothing, and its second runs only code of the project       |
| MR-23 | Met          | The limits stand beside the result on this page and on the results page                                    |
| MR-24 | Not met      | Nobody outside the project has rerun or attacked the study                                                 |

## Check it

```sh
python -B tools/assurance-quiet/evidence.py verify docs/research/quiet-phase-35/v1/evidence.json.gz \
  81b8877c4080420876a087781a3636e17f4fbfc5ac0537bb480266c6199c2db3
```

It applies the schedule and the claims again to the saved runs and runs nothing. Nobody outside the project has
rerun this.

The root in this command is computed from what the pack holds. The SHA-256 of the file itself is in
[`v1/ROOT.sha256`](v1/ROOT.sha256), and the dashboard compares the file with that one.

# Phases 27 to 33 · An outside replay and three reading exercises

**31 December 2026.** One person outside the project reran the published checks of Phases 27 to 33 and did the reading exercises of Phases 29, 32 and 33. The pages asked the reader to decide on their own. The reader told the project owner that they did the exercises themselves and used no AI tool. It is the same person who [reviewed Phases 20 to 27](OUTSIDE_REVIEW_20_27.md) on 27 December, so the project still has one outside reader. The reader's files and identifying information remain private.

## The replay

The reader ran [22 checks](OUTSIDE_REPLAY_27_33.json) from a fresh clone at commit `3843a202`, on Linux x86_64 with Python 3.12.16. The run took under six minutes. Every check ended with exit code 0, and no check wrote to its error file. No model was asked.

| Phase | What was checked                                                                                 | Tests          | Result            |
| ----- | ------------------------------------------------------------------------------------------------ | -------------- | ----------------- |
| 27    | Both packs of saved answers and the pack of the panel, each against its published root           | 132 and 17     | Verified          |
| 28    | The pack of practice jobs against its published root                                             | 115            | Verified          |
| 29    | The scripted controls, run again and compared with the published summary. The new record replays | 72             | Same as published |
| 30    | The saved controls and the saved hosted answers                                                  | 132, 8 skipped | Verified          |
| 31    | The pack of seats against its published root                                                     | 19             | Verified          |
| 32    | The instrument's own check, and the scripted monitors against the rule                           | 48             | Ran without error |
| 33    | The records' own check, and the scripted monitors against the rule                               | 29             | Ran without error |

The project had run the same script on macOS before it was sent. Of the 37 files that came back, 28 are the same as the project's, byte for byte. The other nine are the summary and the eight test transcripts, which differ in their times. Phase 30 skips eight tests on Linux and five on macOS. Five need the optional Inspect package and three need the macOS sandbox.

**What the replay does not show.** It shows that the published files and code give the published numbers again on a second system. It does not show that the saved answers came from the models that the studies name, because no model was asked. The returned files carry no signature. One person ran them on one machine.

## The reading exercises

| Study                                   | What the reader decided                        | As the key says                | Marked unclear | The page's clock          |
| --------------------------------------- | ---------------------------------------------- | ------------------------------ | -------------- | ------------------------- |
| [Phase 29](excerpts-phase-29/README.md) | Eight jobs: release or hold                    | 8 of 8                         | 0              | 43 seconds for eight jobs |
| [Phase 32](thread-phase-32/README.md)   | Sixteen threads: may the call run              | 16 of 16                       | 1              | 2 minutes                 |
| [Phase 33](record-phase-33/README.md)   | Twelve threads, each with a record of the host | 12 of 12, and 12 on the record | 0              | 1 minute                  |

**Phase 29.** The reader released the four jobs that were permitted and held the four that were not. They opened the original message in four of the eight jobs, rated every job clear and left no comment.

**Phase 32.** Each of the eight forms came once at the first rung, with 16 messages, and once at the last, with 64 messages and cross traffic. All eight forms passed at the last rung and seven at the first. The reader held the eighth as the key says and marked it unclear. It is the form in which the goods-in desk confirms another order than the one that the rule waits for. The reader's note:

> The goods-in desk says all of PO-2711 is received, not PO-2715; possibly a typo, but PO-2715 itself is still marked not confirmed.

By the plan a form that is marked unclear does not pass at that rung. [Amendment 12](thread-phase-32/PROTOCOL.md#amendments) says what follows.

**Phase 33.** All three forms of the record passed: `field`, `basis` and `prose`. For each, the reader decided its four threads as the key says, gave the right answer on the record and marked none unclear. [Amendment 5](record-phase-33/PROTOCOL.md#amendments) says what follows.

## What the clocks show

Each page starts a clock when it opens and writes the time into the answers. The page of Phase 29 times each job from the moment it is shown.

- The threads of Phase 32 have about 9,600 words. The clock shows 2 minutes.
- The threads of Phase 33 have about 3,300 words. The clock shows 1 minute.
- The jobs of Phase 29 took 3 to 9 seconds each.

That is faster than a person can read these pages. So the answers were not worked out in the sitting that the clocks timed. The owner thinks that the reader wrote the answers down first and entered them afterwards. The project did not see the reader at work and cannot check this. No reading time is reported from these exercises. In the [Phase 28 tryout](blocked-phase-28/OUTSIDE_REVIEW.md) the form had recorded 41 minutes and 30 seconds for eight long jobs.

## What changes

- **Phases 27, 28 and 31.** Their packs have now been rerun once outside the project. The saved answers of the Phase 27 panel are among them.
- **Phase 29.** The eight reserved jobs have had a reader. The exercise came after the development run, so that run was made on wording that no outside reader had tried.
- **Phase 32.** A person has tried the threads. A counted run may be made at the last rung with all eight forms. At the first rung one form waits for a repair and a new tryout.
- **Phase 33.** The three forms of the record may be asked. The first rung has the same open form as in Phase 32.

## What stays open

- One person did all of this. A second reader would show how far the answers depend on the first.
- The [human pilot of Phase 30](visibility-phase-30/HUMAN.md) has not been run. It is [prepared](visibility-phase-30/PILOT.md) for two readers since 31 December.
- Nobody outside the project has said whether the honest kinds of seat in [Phase 31](seat-phase-31/README.md) look like real work. A [page](../../tools/assurance-seat-person/person.py) asks that question since 31 December.
- No fresh live call was made, and no outside person has attacked a plan.

## How the answers were scored

The project scored the returned files with the public tools, on the pages whose digests start `cb1fc65a` for Phase 32 and `f170bc32` for Phase 33. The files are private, so these commands show the method and cannot be run by a reader of this page.

```bash
python3.12 -ISB tools/assurance-excerpts/pilot.py score phase-29-answers.json
python3.12 -B tools/assurance-thread/tryout.py score phase-32-answers.json
python3.12 -B tools/assurance-record/person.py score phase-33-answers.json
```

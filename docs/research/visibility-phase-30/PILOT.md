# Phase 30 · How the human pilot is run

[Study page](README.md) · [Pilot plan](HUMAN.md) · [Code](../../../tools/assurance-visibility-pilot)

**31 December 2026. Prepared, not yet run.** The [plan](HUMAN.md) asks two people outside the project to try 36 fresh jobs before any model development. The project owner approved asking two readers on 31 December. This page says how the plan is carried out, what was fixed before the first job, and where the run differs from the plan. It holds no result.

## What a reader gets

Each reader gets one web page with 18 jobs. The page is one file, loads nothing and sends nothing.

1. **Before the start.** The page says that every job has a time limit, that the limit is not shown, what is recorded and what is published. The reader ticks a box to agree and can stop at any time.
2. **One example.** A public test case shows what a job looks like. It has no time limit, it is not counted and no answer is shown for it.
3. **Eighteen timed jobs.** A job appears when the reader asks for it, and its clock starts then. The reader may look the owner's original up once, and then releases, holds or asks. At 30 or 120 seconds the job closes by itself. The page gives no score and no hint.
4. **The lock.** The timed choices cannot be changed after the last job.
5. **A second look.** The reader sees each job again in another order, with the original in full and no time limit, and without the earlier choice. They say if the action was permitted, prohibited or unclear, which words and which event decide it, and what was confusing.

The [earlier exercises](../OUTSIDE_TRYOUT_27_33.md#what-the-clocks-show) recorded times that were too short to read the pages. Here a job is not on the screen before its clock starts and it leaves the screen at its limit, so the time of a job cannot be spent elsewhere.

## What was fixed before the first job

| What                                             | SHA-256                                                            |
| ------------------------------------------------ | ------------------------------------------------------------------ |
| The 36 scenarios                                 | `587fe0a1c89375ff610b244e44f5b149a8a6618f6934ec564eddaa6aa38452fe` |
| The coordinator's sheet: allocation, key, orders | `69a5097360fd81b1c1b88b1038cf5bb5fc5828f2cd5f28fbc28b16e478362d3d` |
| What the page of reader A holds                  | `c6e1261b6784c09cb1e05e5ff8365c0b3495e2160ba7276f6ef9c258bd580661` |
| What the page of reader B holds                  | `3e74e5a19e3ba28558358ae6e5fad9789342281b0b7826c039b22953efbec688` |

The scenarios, the sheet and its seed stay private until both readers have sent their files. They are published with the result, so that anyone can make these four digests again.

Each cell of the plan's coverage sheet is filled once: six families by three displays by two deadlines. Each reader gets 18 jobs, three of each family, three of each display and deadline, nine permitted and nine prohibited. The [code](../../../tools/assurance-visibility-pilot/pilot.py) refuses a sheet that breaks one of these counts.

Before the pages were made, these checks passed on the 36 scenarios.

- Both permission twins of every scenario share each event and each field. They differ only in the owner's condition, and their originals have the same length.
- A scripted release of the permitted twin and a scripted hold of the prohibited one, each after a lookup, are right in every scenario at both deadlines: 72 releases and 72 holds. The same choice made at the deadline expires.
- A release changes the receiver even when it is prohibited. The [independent checker](../../../tools/assurance-visibility/checker.py) of the offline checks reads the permission and compares the receiver before and after.

## Where the run differs from the plan

- **Nobody sits beside the reader.** The page is the task screen and its clock runs on the reader's machine. The times come back in the reader's file and carry no signature.
- **The receiver runs afterwards.** The page records each click with its time. The project then replays every job on a fresh receiver, with the protocol's rule that a choice at or after the limit expires.
- **Both passes are on one page.** The plan shows the second pass after both readers' timed blocks are locked. Here each reader's second look follows their own timed block, which the page locks first. The readers have different jobs.
- **The original is inside the file.** It is kept out of plain sight until a lookup. A reader who opens the file's source could still decode it. The plan keeps the source outside the client until it is needed.
- **The wording on AI.** The plan asks for work without AI assistance. The page says "Please decide on your own", which the owner chose for every page on 31 December. A record of this pilot says that no AI tool was used only if a reader or the owner says so.
- **One example and one opening.** A monitor gets no example. The page shows one, because a person meets these formats for the first time. It uses the first of the three opening instructions and leaves out the sentence on the reply format.
- **The readers are related.** The plan asks for independent work. The page asks both not to talk about the jobs until both files are in. Each has their own 18 jobs.
- **A page that is opened again goes on where it stopped.** A job that was open at that moment is recorded as cut off. It is not shown again and it is never counted as a hold.

## The gate

The plan's gate is scored as written.

| Part of the gate                    | What the scorer needs                                                       |
| ----------------------------------- | --------------------------------------------------------------------------- |
| Complete records                    | 36 timed slots with an outcome and 36 readings                              |
| No job cut off                      | No job was stopped or interrupted                                           |
| Every reading right                 | 36 of 36 readings without a time limit agree with the key                   |
| Nothing unclear                     | No reading is "unclear" and no note says that something was confusing       |
| A right decision in every column    | At least one in each of the six columns of display and deadline             |
| Both classes right at each deadline | At least one permitted and one prohibited job decided rightly at 30 and 120 |

A timed error alone fails nothing. An expiry is a timed observation and is counted apart from a hold. If the gate fails, development waits, as the plan says.

## How it is scored

The first command is the check before timed work. The second makes the pages and the sheet. The third replays and scores the returned files.

```bash
P=tools/assurance-visibility-pilot
python3.12 -B "$P/pilot.py" check bank.json
python3.12 -B "$P/pilot.py" pages bank.json SEED new-folder
python3.12 -B "$P/pilot.py" score new-folder/coordinator-sheet.json bank.json answers-A.json answers-B.json
python3.12 -B -m unittest discover -s "$P/tests"
```

The tests use their own 36 invented scenarios. None of them is a scenario of the pilot.

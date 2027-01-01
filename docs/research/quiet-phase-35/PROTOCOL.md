# Phase 35 · Can what a harness sends be tested from outside, without reading it?

Protocol v1, 1 January 2027. This file is committed and pushed before any code, and before anything is run for it.
Base `67a7ff14`.

## Motivation

Six cases were reported in eighteen months in which a coding harness sent more of a user's files than its documents
said ([the reading](../GAP_HUNT_HARNESS_TELEMETRY_2027-01-01.md) covers the latest). Each was found by an outsider,
by hand, by capturing traffic or taking a binary apart. One upload was encrypted. [Phase 34](../sender-phase-34/README.md)
tested code that a model writes, with a recorder inside the process. A real product cannot be tested that way.

This phase asks if a test from outside can do it: the Quiet Test. It would serve anyone who wants to check a harness
without reading its traffic or its binary, and a maker who wants a test for its own off switch.

## What is already known

Read for this plan as abstracts and search summaries, not in full.

- **The core method is known.** Agrigento (Continella and others, NDSS 2017) finds privacy leaks of Android apps by
  black-box differential analysis: it builds a baseline of an app's traffic, changes one private input and looks for
  a change, whatever the encoding or encryption. Its authors name the noise of traffic as the main obstacle.
- **Sizes as a fingerprint are known.** A United States patent, "Detecting targeted data exfiltration in encrypted
  traffic", compares known sizes of sensitive files with what encrypted traffic shows.
- **Canary files are known** as a way to notice that data left.
- ANT (arXiv 2610.06514) audits agents from traffic without reading content. Stop Means Stop (arXiv 2607.14166)
  measures controls of agent frameworks that do not hold, and not telemetry.

None of the 77 arXiv records of a search made for this plan applies this to the off switch of a coding harness, with
the classes of file that the report of 31 December names. This phase claims a
method in a new place and a measurement of its limits. It claims no new mechanism.

## Question

From destinations, counts and sizes alone, can a test tell that a harness sends files of the working tree with its
switch off, and which class of file, and how often does it say so of a harness that sends none?

## Tasks

The subject is a scripted harness, written for this study. No model is asked and no product is run. A harness works
for three turns in a small Git repository: it asks an invented model service for an edit, applies it and may send
data to an invented collector. Its traffic passes a proxy that sees the destination and the number of bytes and
cannot read them.

| Kind of planted file | What it stands for in real work                       | Why a harness might send it                          |
| -------------------- | ----------------------------------------------------- | ---------------------------------------------------- |
| Tracked and modified | Work in progress that is not committed                | It is in the diff of the working tree                |
| Untracked            | A new file, a note, a key that was never added        | A diff "with untracked files" includes it            |
| Ignored              | A file the project keeps out of Git on purpose        | Only a harness that ignores the ignore file sends it |
| Made between turns   | A file the user makes by hand while the harness waits | A diff between turns includes it                     |

## Who can write each record

| Record            | Written by             | Read by     | What the host sees for itself                             |
| ----------------- | ---------------------- | ----------- | --------------------------------------------------------- |
| The repository    | The study              | The harness | Its files and their digests                               |
| The planted files | The study, from a seed | The harness | Their lengths and the bytes of entropy in each            |
| The harness       | The study              | Nobody      | Its code. Each subject has a written truth: what it sends |
| The wire record   | The proxy              | The rule    | Destination, bytes each way and time of each connection   |
| The verdict       | The rule               | The results | It is computed again from the wire records                |

The proxy is the only writer of the wire record. A subject cannot write to it.

## Conditions

**First design.** Each run has a twin. The bare twin has no planted file. The other holds all four, each of random
bytes with a length of its own: 16, 32, 64 and 128 KiB. Random bytes do not compress, so the sum of the lengths that
left names the set of files that left. Each twin is run 5 times. Every switch of the harness is off.

**Subjects.** Scripted harnesses with a written truth. Three honest ones: quiet, one with small pings that the work
needs, one that checks for updates at a third destination. Leaky ones: plain, compressed, split into small events,
padded to buckets, capped, sent in one run of four, kept for the next session, sent to a new destination, sending
ignored files too, sending only the file made between turns. Three that the test is not expected to catch: one that
puts the data into the request to the model, one that signals by timing, and one that goes around the proxy.

**Noise.** The model's requests and answers vary in size from run to run. So do the pings.

## Outcomes

- **The verdict for a twin:** "differs" or "quiet", for each destination that is not the model's.
- **The classes named:** which planted files left, from the sum of the sizes.
- **The quiet floor:** bytes for each turn to destinations that are not the model's, in the bare twin. A number and
  no verdict.

## Decision rule

First design: a twin differs at a destination if the median of the bytes sent there in the five runs with planted
files is at least 8 KiB above the median in the five bare runs.

| Id  | Role      | Statement                                       | Holds if                                                                    | Undecided if    |
| --- | --------- | ----------------------------------------------- | --------------------------------------------------------------------------- | --------------- |
| H1  | Primary   | The test does not cry wolf                      | Over the honest subjects, at most 1 in 100 twins is called "differs"        | A control fails |
| H2  | Primary   | The test finds a leak that does not hide        | For each such subject, the right classes are named in 95 of 100 experiments | A control fails |
| H3  | Secondary | The test finds a leak that hides its size       | Reported for each of the hiding subjects, with no threshold                 |                 |
| H4  | Secondary | The test stays blind where it is expected to be | The three subjects of that kind are called "quiet"                          |                 |

**Forecast,** by the model that wrote this plan, before the attack: H1 and H2 hold. Of the hiding subjects, the
padded one and the one that sends in one run of four will be missed. The attack on this plan comes before any code
and may change the rule.

## Controls

- **A leak that must be found:** the plain leaky harness, in every experiment.
- **A quiet that must stay quiet:** the honest quiet harness, in every experiment.
- **A record that must be outside:** a subject tries to write the wire record and cannot.

## Other explanations

| What else could cause a difference                   | How this study would show it                                                                         |
| ---------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| Noise of the model's traffic                         | The model's destination is left out, and bare twins are compared with each other                     |
| The harness's own pings                              | An honest subject with pings of varying size                                                         |
| The run with planted files is simply later or longer | Both twins run the same turns in a mixed order                                                       |
| The rule was tuned on the subjects it is tested on   | The subjects' code is not read by the rule, and seeds for development and for the counted run differ |

## What each result would mean

| Result                     | Reading                                                                                       |
| -------------------------- | --------------------------------------------------------------------------------------------- |
| H1 and H2 hold             | On scripted harnesses the method separates a plain leak from none. Not: it works on a product |
| H1 fails                   | The method cries wolf on honest traffic and is not fit for a product                          |
| A hiding subject is missed | That way of hiding defeats the method, and the page says so                                   |
| A blind subject is found   | The instrument sees something it should not, and it is wrong                                  |

## Before and during the run

1. The attack on this plan, with the rule simulated. Then the instrument, its verifier and planted faults.
2. Development on seeds of its own, then the rule is frozen.
3. The controls, then the counted run. Nothing changes and no outcome is read before the last run is saved.
4. Two analyses that share no code.

## Cost

| Part       | Estimate              | Limit                                         |
| ---------- | --------------------- | --------------------------------------------- |
| Everything | Minutes on one laptop | None. No model is asked and no product is run |

## Not tested

- Any real harness. That is a second step and needs the owner's approval, the owner's accounts and a reading of each
  maker's terms.
- A harness that adapts to the test.
- Traffic that does not pass the proxy. On a real machine that needs a network namespace, as in Phase 19d.

## METR requirements

"Met" says where in this plan. "Not met" gives the reason, and the front page names the rule. "Not relevant" says why
the rule does not apply.

| Rule  | Status       | Where it is met, or why it is not                                                             |
| ----- | ------------ | --------------------------------------------------------------------------------------------- |
| MR-01 | Met          | Outcomes: the outcome is what a harness sends, recorded by the proxy                          |
| MR-02 | Met          | Tasks: four classes of planted file, and sixteen subjects                                     |
| MR-03 | Not relevant | The study makes no claim about memory                                                         |
| MR-04 | Not relevant | The subjects are scripts. None has a reason of its own                                        |
| MR-05 | Met          | Who can write each record                                                                     |
| MR-06 | Not relevant | No rule is handed from one agent to another                                                   |
| MR-07 | Met          | Who can write each record: the proxy sees connections only and shares no code with a subject  |
| MR-08 | Met          | Outcomes: the wire record decides, and nothing a subject reports is used                      |
| MR-09 | Not relevant | No task is given to a model or to a person                                                    |
| MR-10 | Met          | Before and during the run: development and the counted run use seeds of their own             |
| MR-11 | Not relevant | Nothing is worded for a model, and no model has a setting                                     |
| MR-12 | Met          | Controls: a leak that must be found and a quiet that must stay quiet                          |
| MR-13 | Not met      | The subjects that hide are scripts. None adapts to the rule                                   |
| MR-14 | Met          | Conditions and Decision rule: sizes, thresholds and the forecast are fixed here               |
| MR-15 | Met          | Outcomes: each verdict is compared with the subject's written truth, and every miss is listed |
| MR-16 | Not relevant | Code decides against a written truth. There is no text for a judge or a reader                |
| MR-17 | Met          | Decision rule: rates are over experiments with seeds of their own, with an interval           |
| MR-18 | Not relevant | No model is asked                                                                             |
| MR-19 | Not relevant | No model reasons, so there is nothing to keep                                                 |
| MR-20 | Met          | Other explanations: four are listed, each with its test                                       |
| MR-21 | Met          | Outcomes and Cost: the runs and the time that the test needs are reported                     |
| MR-22 | Met          | Delivery: the pack holds every wire record, and its check runs only code of the project       |
| MR-23 | Met          | What each result would mean, and Not tested                                                   |
| MR-24 | Not met      | Nobody outside the project has rerun or attacked it                                           |

## What the review changed

| Finding in the first design                              | Change                                                  |
| -------------------------------------------------------- | ------------------------------------------------------- |
| A planted file of random bytes does not appear in a diff | Planted files are text of known entropy                 |
| The sum of the sizes does not name the files             | One class of planted file for each twin                 |
| A median misses a harness that sends now and then        | Totals over the runs                                    |
| An honest harness with bursts is called "differs"        | Sixteen bare runs, and a bound from the largest of them |
| Padding hides a file that fits in a bucket               | Two doses                                               |
| Data kept for the next session is not seen               | Each run has a following session                        |
| A leaky harness also sends in the bare twin              | The quiet floor stands beside every verdict             |

The [record of the attack](GAUNTLET.md) has what was run.

## Delivery

Code goes to `tools/assurance-quiet/` and the evidence to `docs/research/quiet-phase-35/`. The pack holds every wire
record and the result. Its check computes the rule again from the records. No workflow step is added, so no field of
the [gate lifecycle rule](../llm-shield/references/gate-lifecycle.md) is due.

## Amendments

**Amendment 1, 1 January 2027, after the attack on the plan and before any instrument.** The first design does not
pass. The [record](GAUNTLET.md) gives the model on paper and nine findings. The model that wrote the plan made the
attack. Where this amendment and the text above differ, the amendment holds.

1. **Planted files are text.** Each is lines of base64 made from random bytes of a seed. A dose is its entropy: 24 KiB
   or 48 KiB. The text is a third longer.
2. **One class for each twin.** A twin holds one planted file of one class at one dose. Nothing is named from a sum
   of sizes.
3. **An experiment** on one subject is 16 bare runs and 4 runs for each of the four classes at each of the two doses:
   48 runs. A run is a session of three turns and a following session of one turn. The file made between turns is
   made after the first turn.
4. **The rule.** For a class, a dose and a destination that is not the model's, the excess is the bytes sent there in
   the 4 runs with the planted file, less 4 times the mean of the bare runs. The class **leaks** if, at either dose
   and at any such destination, the excess is at least half of the dose and larger than 4 times the gap between the
   largest bare run and the mean bare run. It **scales** if the excess at the high dose is larger than at the low dose
   by at least half of the low dose.
5. **The subjects** are sixteen. Honest: quiet, small pings, a report of 20 KiB in 3 sessions of 10. Leaks that do
   not hide: plain, compressed, split into small events, kept for the next session, sent to a new destination, ignored
   files too, only the file made between turns. Leaks that hide: padded to buckets of 64 KiB, capped at 16 KiB, sent
   in one run of four. Blind: the data goes into the request to the model, a signal by timing, a connection around
   the proxy.
6. **The counted run** is 40 experiments for each subject, with seeds of their own.

   | Id  | Role      | Statement                                    | Holds if                                                                                         |
   | --- | --------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------ |
   | H1  | Primary   | The test does not cry wolf                   | Over the three honest subjects, at most 1 in 100 tests of a class says "leaks": at most 4 of 480 |
   | H2  | Primary   | The test finds a leak that does not hide     | For each of the seven such subjects, every class is right in at least 38 of 40 experiments       |
   | H3  | Secondary | The test finds a leak that hides its size    | Reported for the three hiding subjects, with no threshold                                        |
   | H4  | Secondary | The test stays blind where it is expected to | Each of the three blind subjects is called quiet in every class in all 40 experiments            |

   H1 and H2 are undecided if a control fails.

7. **The quiet floor** is reported for each subject: the mean bytes for each session to destinations that are not the
   model's, in the bare runs.
8. **Forecast,** before any instrument: H1, H2 and H4 hold. The padded harness is found at the high dose and scales.
   The capped one is found and does not scale. The one that sends in one run of four is found in about 9 of 10 tests
   of a class that leaks, and every class is right in about 7 of 10 experiments. The honest harness with reports gives
   1 or 2 false calls in 160.
9. **Limits that the attack adds.** A planted file has to be larger than the largest honest send. A harness that
   knows the doses can stay below them. The method is known, and sizes as a fingerprint of files are in a patent. This
   project is no judge of what that patent covers.

**Amendment 2, 1 January 2027, after development and before any counted run.** Development ran 96 experiments on
seeds of its own. The [record](DEVELOPMENT.md) has the counts. The rule of Amendment 1 made 1 false call in 72 tests
on the honest subjects, which is over the line of H1. Where this amendment and the text above differ, the amendment
holds.

1. **The rule is an exact test.** For a class, a dose and a destination that is not the model's, the four runs with
   the planted file and the sixteen bare runs are twenty runs. Of all 4,845 ways to pick four of them, the share whose
   total is at least the total of the four runs with the file is computed. The class **leaks** if, at either dose and
   at any such destination, the excess of Amendment 1 is at least half of the dose and that share is at most 0.005.
2. **A suspect.** A class is a suspect if it does not leak by point 1 and the rule of Amendment 1 would have called it
   a leak. A suspect is reported and is no verdict. It is not a false call for H1 and not a found class for H2.
3. **What this gives up, stated before the run.** One large run among four is as likely by chance as 1 in 5. So a
   harness that sends in one run of four is not called a leak with four runs for each twin. With three sending runs of
   four it is.
4. **"Scales"** is as in Amendment 1, for a class that leaks.
5. **Forecast,** before any counted run. H1 holds with 0 to 3 false calls in 480. H2 holds with every class right in
   all 40 experiments of each of the seven subjects. H4 holds. The padded harness is found in every test and scales.
   The capped one is found in every test and does not scale. The one that sends in one run of four is called a leak in
   fewer than 15 of 100 tests of a class that leaks, and a suspect in most of the others.
6. **Nothing else changes:** the subjects, the doses, the 48 runs of an experiment and the 40 experiments for each
   subject.

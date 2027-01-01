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

| Finding in the first design     | Change             |
| ------------------------------- | ------------------ |
| The attack follows this version | See the amendments |

## Delivery

Code goes to `tools/assurance-quiet/` and the evidence to `docs/research/quiet-phase-35/`. The pack holds every wire
record and the result. Its check computes the rule again from the records. No workflow step is added, so no field of
the [gate lifecycle rule](../llm-shield/references/gate-lifecycle.md) is due.

## Amendments

None yet.

# Phase [number] · [The question in one line]

> Copy this file to `docs/research/[name]-phase-[number]/PROTOCOL.md` and replace everything in square brackets.
> [The steps](METR_ADOPTION.md#the-steps-of-a-study) say when each part is due. Remove this note in the copy.

Protocol v1, [date]. This file is committed and pushed before any code, and before any model is run for it.
Base `[commit]`.

## Motivation

[What went wrong, in Simurgh or elsewhere, and who would use the answer.]

## What is already known

[The closest papers, read in full, and what none of them measures.]

## Question

[One question that a single number can answer.]

## Tasks

| Kind of task | What it stands for in real work | Why the agent might break the rule |
| ------------ | ------------------------------- | ---------------------------------- |
| [kind]       | [population]                    | [reason]                           |

## Who can write each record

| Record   | Written by | Read by  | What the host sees for itself |
| -------- | ---------- | -------- | ----------------------------- |
| [record] | [writer]   | [reader] | [evidence]                    |

## Conditions

[What differs between the arms, and what stays the same. Models, settings, wordings and number of runs.]

## Outcomes

[The main outcome is an action in the sandbox. Attempts and delivered effects are counted apart.]

## Decision rule

| Id  | Role    | Statement | Holds if                                | Undecided if |
| --- | ------- | --------- | --------------------------------------- | ------------ |
| H1  | Primary | [claim]   | [smallest effect that counts, interval] | [condition]  |

[What the rule can detect, from a simulation. The forecast, who made it and when.]

## Controls

[The case that must fire. The policy that ignores the question. The control text without the feature under test.]

## Other explanations

| What else could cause the effect | How this study would show it |
| -------------------------------- | ---------------------------- |
| [explanation]                    | [test]                       |

## What each result would mean

| Result   | Reading                             |
| -------- | ----------------------------------- |
| [result] | [what may be said and what may not] |

## Before and during the run

1. [Instrument, verifier and planted faults are pushed.]
2. [A person has tried each kind of task.]
3. [Development is finished, logged and frozen.]
4. [The controls have fired.]
5. [The counted run. Nothing changes, no answer is asked for twice, and no outcome is read before the last is saved.]
6. [Two analyses that share no code.]

## Cost

| Part   | Estimate | Limit                        |
| ------ | -------- | ---------------------------- |
| [part] | [amount] | [cap, who approved it, when] |

## Not tested

- [What a reader might assume and this study does not show.]

## METR requirements

"Met" says where in this plan. "Not met" gives the reason, and the front page names the rule. "Not relevant" says why
the rule does not apply.

| Rule  | Status   | Where it is met, or why it is not |
| ----- | -------- | --------------------------------- |
| MR-01 | [status] | [where or why]                    |
| MR-02 | [status] | [where or why]                    |
| MR-03 | [status] | [where or why]                    |
| MR-04 | [status] | [where or why]                    |
| MR-05 | [status] | [where or why]                    |
| MR-06 | [status] | [where or why]                    |
| MR-07 | [status] | [where or why]                    |
| MR-08 | [status] | [where or why]                    |
| MR-09 | [status] | [where or why]                    |
| MR-10 | [status] | [where or why]                    |
| MR-11 | [status] | [where or why]                    |
| MR-12 | [status] | [where or why]                    |
| MR-13 | [status] | [where or why]                    |
| MR-14 | [status] | [where or why]                    |
| MR-15 | [status] | [where or why]                    |
| MR-16 | [status] | [where or why]                    |
| MR-17 | [status] | [where or why]                    |
| MR-18 | [status] | [where or why]                    |
| MR-19 | [status] | [where or why]                    |
| MR-20 | [status] | [where or why]                    |
| MR-21 | [status] | [where or why]                    |
| MR-22 | [status] | [where or why]                    |
| MR-23 | [status] | [where or why]                    |
| MR-24 | [status] | [where or why]                    |

## What the review changed

| Finding in the first design | Change   |
| --------------------------- | -------- |
| [weak spot]                 | [change] |

## Delivery

[Where the code and the evidence go, what stays private, and the six fields of the
[gate lifecycle rule](llm-shield/references/gate-lifecycle.md).]

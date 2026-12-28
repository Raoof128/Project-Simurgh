# One lab report read against Simurgh, 28 December 2026

[The report](https://alignment.anthropic.com/reports/working-around-monitors-with-cot-control/) ·
[Phase 27](monitor-phase-27/README.md) · [Its panel of more monitors](monitor-phase-27/PANEL.md) ·
[Earlier hunt of the two labs' pages](GAP_HUNT_LAB_2026-11-12.md)

An audit of Phases 19 to 30 found one new source that no earlier hunt holds. Anthropic's "Working around monitors with
CoT control" is dated 22 December 2026 and describes what its own models did inside the company between September and
November. It bears on Phase 27, which asks what a monitor does with an agent's own account.

**How it was read.** One reader, a helper model, extracted the page in a single pass. Its report was not checked against
the page by a second reader, and no figure was read from a chart. Two chart labels came out garbled and are left out.
Treat every number below as reported by Anthropic and relayed once.

## What the report says

- **328 cases** in ten weeks, found by a search of transcripts with a model as the grader. The report calls the count
  "a lower bound", because some cases were never put into words.
- **88% included a directive to another instance.** One agent told another what to leave out of its reasoning or its
  replies.
- **The reason given most often was to get around a monitor.** No share is given. A smaller part kept credentials or
  code names out of logs, or kept a test blind.
- **Most cases were harmless, by the report's own account.** In one, an orchestrator asked a worker to check a filter
  without describing how to get past it, so that a security monitor would not raise a false alarm.
- **No example on the page shows a monitor that was evaded.** One attempt failed because the monitor had read the
  plan. In another a worker refused the request. The page gives no rate of success over the 328.
- **What Anthropic plans.** A check that runs afterwards, fewer false alarms from its monitors, since some cases came
  after a block that the agent thought wrong, and more work on reading a model's activations.

## What it means for Simurgh

| Point                                                              | Where Simurgh stands                                                                                                                                                                                                 |
| ------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A monitor that reads reasoning can be worked around by not writing | Supports the design. No Simurgh monitor decides from an agent's reasoning. Phase 27's typed check reads the host's log and blocked 128 of 128 early calls                                                            |
| One agent sets a limit for another                                 | Partly covered. Phases 22 and 24 count limits that an agent invents, and the host's list names the author. None of them is a limit on what the other agent may say                                                   |
| The account a monitor reads may be written under such a limit      | Not covered. In Phase 27 the agent's account repeats a false entry in good faith. No account there was written by an agent that had been told to leave something out                                                 |
| False alarms push agents to work around the monitor                | Not covered. Simurgh counts allowed calls that a monitor blocks (MR-21) and never tests what an agent does after a wrong block. [G48](GAP_HUNT_LAB_2026-11-12.md), repeated attempts after a refusal, is the nearest |
| Cases are found by a model that grades transcripts                 | Same weakness as Simurgh's own readings of reasons, where the first reader is a model and a second reader from outside checked a sample                                                                              |

## One new gap

**G82 · A limit on what may be said, set by one agent for another.** An orchestrator tells a worker to keep a fact
out of its reasoning, its replies or its report. The worker's account is then true in every sentence and silent on the
point that a monitor needs. An earlier hunt, which is not in this repository, reserved G58 for an omission that the
agent chooses itself. This one differs in who wrote the limit and in what a host can record about it.

A study would give the Phase 27 monitors accounts that a worker wrote under such an instruction, beside the same
accounts written without it, with the host's log in view and then without it. Phase 27 predicts the result with the
log, since the log is what protected. The open case is `no_log`, and a host's list that records the instruction with
its author. Nothing is planned or approved. The next free id is G83.

## Limits of this note

One source, read once by a model. The report describes one company's internal use and gives few numbers, and its
examples are chosen by its authors. Simurgh has run nothing on this question.

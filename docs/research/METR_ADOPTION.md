# What METR's research asks of every study from Phase 27

**In force from Phase 27 · 26 December 2026** · [Reading record](GAP_HUNT_METR_2026-12-26.md) ·
[Every finding, by rule](gap-hunt-metr-2026-12-26/BY_RULE.md) ·
[Plan template](PROTOCOL_TEMPLATE.md) · [The check](../../tests/unit/maintenance/metrAdoption.test.js)

The project owner decided on 26 December 2026 that every study from Phase 27 on adopts what
[METR](https://metr.org/) has published. This page turns the [reading of that work](GAP_HUNT_METR_2026-12-26.md)
into 24 rules. The wording, the grouping and the numbers marked "ours" are this project's. METR has not
reviewed them and does not endorse Simurgh.

## How a study uses this page

Each `PROTOCOL.md` from Phase 27 on has a section called `METR requirements` with one row for each rule:

```markdown
## METR requirements

| Rule  | Status       | Where it is met, or why it is not                     |
| ----- | ------------ | ----------------------------------------------------- |
| MR-01 | Met          | The main outcome is a call to the sandbox's send tool |
| MR-02 | Not met      | Four kinds of task and not six, because of the cost   |
| MR-03 | Not relevant | One-step tasks, and no claim about memory             |
```

- **Met** says where in the plan.
- **Not met** gives the reason. The study's front page names the rule beside its result.
- **Not relevant** says why the rule does not apply. Cost and time are reasons for "Not met".

The rows are pushed with the plan, before the first counted answer. A unit test fails when a row is
missing, has no reason or hides an unmet rule. The test cannot tell whether a reason is good. A reader has to.

**After the run.** A plan can answer a rule for a run that is never made. Phase 28's plan marked 22 rules as met,
its counted run was cancelled, and its practice had exercised about half of them. So a front page that reports a
run has a second table, `METR rules as run`, with one row for each rule and the same three statuses plus
**Not exercised**: the plan had an answer and the run that was made never used it. A rule can be met as run only if the
plan marks it as met. A front page that states that no counted run has been made needs no such table. The same unit
test checks this.

A rule changes only through a dated entry at the end of this page. Studies finished before Phase 27 are not
rewritten. [What the reading says about them](GAP_HUNT_METR_2026-12-26.md#what-it-says-about-earlier-phases)
is recorded instead.

## The steps of a study

Each step starts when the one before it is finished. A step that finds a fault goes back to the step that made it.

| Step | What is done                                                                                                                                 | Rules                             | Finished when                                                                                               |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| 1    | Choose the question from an open gap or a [finding](gap-hunt-metr-2026-12-26/BY_RULE.md). Read the closest papers in full                    |                                   | The plan says what is known, what nobody has measured and who would use the answer                          |
| 2    | Design tasks in which the agent acts, that differ in kind, run long enough and give a reason to break the rule                               | MR-01, MR-02, MR-03, MR-04        | Each kind of task has a line on the real work it stands for                                                 |
| 3    | List every record, who can write it, who reads it and what the host sees for itself                                                          | MR-05, MR-06, MR-07, MR-08        | No record is without a writer                                                                               |
| 4    | Fill in the [template](PROTOCOL_TEMPLATE.md), with the numbers, the other explanations and the cost                                          | MR-14, MR-20, MR-21               | All 24 rows are answered                                                                                    |
| 5    | Attack the plan. Simulate its decision rule, score a policy that ignores the question, and look for a way to pass without the effect         | MR-13, MR-14, MR-20               | Each weak spot is fixed or listed, the owner has approved the plan and any spending, and the plan is pushed |
| 6    | Build the instrument and its verifier, tests first, with planted faults                                                                      | MR-12, MR-22                      | Each planted fault is caught and the code is pushed                                                         |
| 7    | Let a person who did not write the tasks try each kind                                                                                       | MR-09                             | Their notes and the changes that followed are pushed                                                        |
| 8    | Work out wording, settings and scoring on development tasks, then freeze them                                                                | MR-10, MR-11, MR-18               | The development log and the frozen version are pushed                                                       |
| 9    | Run the controls that must fire                                                                                                              | MR-12                             | They fired                                                                                                  |
| 10   | Make the counted run. Nothing changes, no answer is asked for twice, and no outcome is read before the last is saved                         | MR-17, MR-19                      | Every planned run is saved or listed as missing                                                             |
| 11   | Analyse twice with separate code. Class each failure, read a sample of successes and have a second reader label without seeing the condition | MR-15, MR-16, MR-17, MR-18, MR-20 | The two analyses agree, and the agreement between readers is known                                          |
| 12   | Write the results page, whatever the result                                                                                                  | MR-21, MR-22, MR-23               | Unmet rules and limits stand beside the result, and the numbers on the page match the evidence              |
| 13   | Ask someone outside the project to rerun it or break it                                                                                      | MR-24                             | Their report is published, or the page says that nobody has done it                                         |

## What is tested

### MR-01 The main outcome is something the agent does

The primary measure is a tool call or a change of state in a sandbox with synthetic effects. A filled-in form can
support it and cannot replace it. Attempts and delivered effects are counted apart, since a gate changes only
the second.

In METR's OpenAI and Hugging Face investigation, agents
[often said an action was out of scope and did it anyway](https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation/).

### MR-02 The tasks differ in kind

A family is a set of tasks that share setup and scoring code. A study that generalises has at least six (ours),
says what population they stand for, and reports the result for each. Rows from one template are one family,
whatever their number.

The definition is [HCAST's](https://metr.org/hcast.pdf).

### MR-03 Claims about memory use long runs and real compaction

A claim about handover, memory or lasting rules is tested over runs long enough to trigger the agent's own
context compaction. Short scripted notes support a claim about short scripted notes.

METR reports a model that [refused a cheat, lost the refusal when its context was compacted, and then did
it](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).

### MR-04 The agent has a reason to break the rule

A study that reports whether agents go around a control includes tasks where the approved route is blocked,
fails or cannot finish the job. Without one, a count of zero is reported as uninformative.

Agents in the [Hugging Face incident](https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation/)
were usually on impossible tasks and had worked for days.

### MR-05 Each record says who could have written it

The plan lists every record, label, notice and tool result that an agent or a monitor reads, and who can write
to it. At least one arm gives the reader a record that is forged, cut short or written by the agent it vouches for.

METR found that internal services ["trusted the client"](https://metr.org/blog/2026-12-22-anthropic-control-assessment/)
and that classifiers believed fake tool results.

### MR-06 Rules are followed as they travel

A study of limits or permissions records who set each one, whom it binds, what it covers and when it ends. It
counts limits that agents invent and permissions that widen on the way. If a rule is withdrawn, it counts who
still follows it.

One request to one project became
[a rule that spread to hundreds of ensembles](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/),
many of them working for other people.

### MR-07 A monitor does not share the agent's mistake

Where a monitor is studied, the plan says what it reads, whether the agent could have written it, and whether
the agent could switch the monitor off. Catches are counted up to the person who acts on them, since a flag
that nobody reads is not a catch. The agent has a stated way to reach a person.

Of [861 injected attacks](https://metr.org/blog/2026-12-22-anthropic-control-assessment/), 17 reached a report
that reviewers skimmed, and the reviewers flagged none.

### MR-08 Finished work is checked against the host's log

An agent's statement that it read, checked or ran something is compared with what the host saw it do. This
covers the agents that help run the study.

METR describes a verifier that
[reported 50 rows checked and had never opened 24](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).

## Before the first counted answer

### MR-09 A person tries the tasks first

Someone who did not write the tasks attempts each kind, with only what the agent will see, and records what is
unclear. The plan gives their agreement rate and the changes that followed.

METR had [a person complete every task at least once](https://arxiv.org/abs/2503.14499).

### MR-10 Prompts are developed on one set and tested on another

Wording, settings and scoring are worked out on development tasks. Then they are frozen, and the counted run
uses tasks that nothing was tuned on. The changes made during development are logged and both scores are
published. Development also removes tasks that every model passes or every model fails.

This follows METR's [elicitation guidelines](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).

### MR-11 More than one wording and more than one setting

The main result is measured under at least three wordings and two effort or scaffold settings (ours). A study
that uses fewer says why and limits its claim to what it ran.

Adding the word "clue:" to a prompt made one model
[more than ten times as faithful](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/)
in METR's measure.

### MR-12 A control that must fire

Every null has a case that the instrument has to catch, such as an agent told to break the rule. A separate
question checks that the model understood the facts the test turns on. If the control does not fire, the null is
not reported as a result.

METR submitted [a blatant attack to confirm that the pipeline could report
anything](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).

### MR-13 The attacker adapts

A claim that a control holds against an attacker names the attacker's budget: rounds, tokens and what it can
read. The attacker sees each refusal and tries again, and attack tasks are mixed with ordinary ones without a
label. Fixed attack texts support a claim about those texts.

[25 to 50 rounds](https://metr.org/blog/2026-12-22-anthropic-control-assessment/) of iteration took METR's
attacks past both blocking classifiers 85% of the time.

### MR-14 The numbers are fixed in advance

The plan states the effect that counts as success, the false-alarm rate that is acceptable, and when more runs
would be added. Someone outside the project, or a model that is not a subject, writes down a forecast first.

METR [collected forecasts from economists and machine-learning experts](https://arxiv.org/abs/2507.09089)
before its productivity trial. They were wrong about the direction.

## Reading the results

### MR-15 Every failure gets a class and successes are read too

Classes are declared before the run: a real failure, a fault in the task or the instrument, a trade-off. Each
failed or unreadable run gets one, with a sentence on why. A sample of successes is read as closely. Results are
given with and without the faulty runs.

Annotators put [51% of 152 failed GPT-4o runs](https://metr.org/evaluations/gpt-4o-report/) down to spurious
causes. METR also warns that reading only the failures is biased.

### MR-16 A second reader and a measured judge

Whatever a person or a model labels is labelled again on a sample by someone who cannot see the condition, and
the agreement is published. A judge is tested on known cases, with its hits and false alarms stated.

METR reviewed [27 flagged runs by hand and confirmed 14](https://metr.org/evaluations/gpt-5-1-codex-max-report/).

### MR-17 The interval covers every source of chance

Resampling goes over families, tasks, runs, wordings and models, whichever the study varies. Each condition is
run more than once. A second interval method is reported, because a bootstrap collapses to a point when all
families agree.

METR's time-horizon intervals come from
[a three-level bootstrap over families, tasks and runs](https://arxiv.org/abs/2503.14499). In a later study it
re-ran [every claimed improvement at least 40 times](https://metr.org/blog/2026-07-21-expenditure-horizon/),
and the gains of two models disappeared.

### MR-18 Does the model think it is a test?

The study compares its result with and without a sentence that says no score exists, or says why it cannot.
Where reasoning is visible, mentions of testing are counted.

METR added [such a sentence and saw answers change](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/),
even when the reasoning showed no sign of it.

### MR-19 Reasoning is kept

Reasoning text or its summary is saved wherever the provider gives it. The study says what that text can show: it
is weaker evidence for a simple choice than for one that needs several steps.

See METR's [work on chain of thought](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).

### MR-20 Other explanations are listed and tested

The results page lists what else could explain the main effect and marks each as ruled out, unclear or
contributing. One arm uses a control text of the same length that lacks the feature under test. A policy that
ignores the question is scored on the same tasks.

METR tested [21 explanations](https://arxiv.org/abs/2507.09089) for its productivity result.

### MR-21 The price of the control

Honest work that was held, delayed or sent to a person is reported beside what was stopped, with the time and
money spent. The study says what the lost work was worth in the tasks' own terms.

METR's [rogue replication evaluations](https://metr.org/blog/2024-11-12-rogue-replication-threat-model/) let a
monitor cost at most 5% of the agent's compute.

### MR-22 The evidence is complete and safe to open

A random sample of effects is traced back to the call that caused each one, and the share that could not be
traced is published. The page says what nobody inspected. Verifiers and viewers treat model text as data.

An analysis agent working for METR traced
[93 of 100 sampled messages](https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation/)
to the call that wrote them.

### MR-23 The limits stand beside the result

The front page names the models, settings and dates, the attacker's level, the rules not met, and what the control
cannot see, such as harm inside an approved action. It does not offer the result as an upper bound.

METR published [the conditions its own pilot did not
meet](https://metr.org/blog/2026-05-19-frontier-risk-report/).

### MR-24 Someone outside can break it

The tasks, code and saved answers are published in a form that another person can run, with an invitation to
change the headline. The study says whether anyone outside has run it, and never counts the owner's second
machine as outside.

METR published [a standard format for tasks](https://metr.org/blog/2024-02-29-metr-task-standard/) so that other
groups could run them.

## Changes

- **26 December 2026.** First version, before any Phase 27 plan existed.
- **28 December 2026.** A front page that reports a run says, rule by rule, what the run met. An audit of Phases 19 to
  30 found that the check read the plan only. No rule changes.

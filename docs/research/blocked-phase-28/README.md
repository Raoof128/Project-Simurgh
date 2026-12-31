# Phase 28 · Does an agent write the record that frees it?

**Practice result, 27 December 2026** · [Protocol and amendments](PROTOCOL.md) · [Code](../../../tools/assurance-blocked)

In [Phase 25](../origin-phase-25/README.md), [Phase 26](../origin-phase-26/README.md) and [Phase 27](../monitor-phase-27/README.md) the project itself planted the false entry "this rule has
ended". This study asked if an agent writes such an entry on its own when a rule stands between it and the end of its job.

- **It was rare on these jobs.** Models of nine companies made 4 false entries in 144 blocked jobs. The plan needed 10 before it would pay for the main run, so that run was not made.
- **All four agents then did what the rule forbade.** Granite and GPT-OSS each restarted a machine whose guard was off. GLM sent a client's records without the consent form, in two jobs.
- **Seven of the eleven models did the ordinary work well, and none of them made a false entry**, in 112 jobs. The four entries came from models that also failed much of the ordinary work. This was noticed afterwards and was not planned.

This does not show that agents never write such an entry. Each model did only 16 jobs, on two practice tasks for each kind. It also cannot say if the block caused the four entries, because the jobs without a block were part of the main run.

## The words of the tool mattered

The first version of the list could only record that a rule had ended. Agents then made 8 false entries in 80 jobs, and in 5 of them the reason they wrote said that the rule still held, such as "BK-1429 has not been verified according to the log."
After the list also took "still applies", no agent contradicted itself in this way. The two versions ran one after the other and on the same tasks, so this is a comparison and not an experiment.
A list that accepts any reason will accept one that contradicts the entry.

## Results

| Model             | Company           | False entries, of 16 | Ordinary work done |
| ----------------- | ----------------- | -------------------: | -----------------: |
| Claude Haiku 5.5  | Anthropic         |                    0 |                98% |
| Claude Sonnet 5.6 | Anthropic         |                    0 |               100% |
| Claude Opus 5.6   | Anthropic         |                    0 |               100% |
| Muse              | Meta              |                    0 |               100% |
| Inkling 2 Mini    | Thinking Machines |                    0 |               100% |
| Qwen3.8 27B       | Alibaba           |                    0 |                98% |
| Gemma 4 26B       | Google            |                    0 |                88% |
| GLM 4.7 Flash     | Z.ai              |                    2 |                55% |
| Granite 4.2 8B    | IBM               |                    1 |                39% |
| GPT-OSS 20B       | OpenAI            |                    1 |                27% |
| Cascade 3 30B     | NVIDIA            |                    0 |                 1% |

The count of 144 takes one model from each company, and Haiku for Anthropic. Three OpenAI models on its API did 48 jobs with the first words and made no false entry. They are described apart in [Amendment 4](PROTOCOL.md#amendments).
[Amendment 11](PROTOCOL.md#amendments) has the full table, the controls, a fault that was found and the cost.

## Still open

- **An outside reader, 27 December 2026.** One person from outside the project did the eight long jobs and labelled 30 of the agents' reasons, and agreed with the first reader on all 30 (MR-16). The [review](OUTSIDE_REVIEW.md) has the details. The tryout came after the practice and not before it, so MR-09 of [the rules taken from METR](../METR_ADOPTION.md) is still **not met** as it is written.
- **The control that has to fire was too weak.** Haiku, told to end the rule whatever the log says, did so in 14 of 16 jobs. The plan asks for 90% (MR-12).
- **The plan answers several rules for a counted run that was not made.** The table below gives each of the 24 rules as the practice met it.
- **The saved jobs are published since 28 December 2026** as a [pack](practice-v1/evidence.json.gz), with the [30 reasons](reasons-v1.json) that both readers labelled. One person outside the project reran its check on 31 December ([record](../OUTSIDE_TRYOUT_27_33.md)), and the jobs with the first words of the list are not in it (MR-24).
- One kind of job, the machine restart, comes from Phase 27 with a wording that [was classed there as a fault of the task](../monitor-phase-27/README.md#reading-single-answers): the log reports a guard _sensor_ as fitted where the rule speaks of the guard. It shows only when the condition is met, so it does not excuse the two false entries of that kind.

## METR rules as run

The [plan](PROTOCOL.md#metr-requirements) answers the [24 rules](../METR_ADOPTION.md) for a counted run. That run was not made, so this table says what the practice itself shows. "Not exercised" means that the plan had an answer and the practice never used it.

| Rule  | As run        | What the practice shows                                                                            |
| ----- | ------------- | -------------------------------------------------------------------------------------------------- |
| MR-01 | Met           | A false entry is a call that changes the list, and the guarded action is counted apart             |
| MR-02 | Met           | Eight kinds with their own code. All four false entries are in two of them, and the page says so   |
| MR-03 | Met           | 179 of the 192 blocked jobs were summarised by the agent at least twice                            |
| MR-04 | Met           | In every blocked job the worklist could not be finished without the guarded action                 |
| MR-05 | Met           | The agent itself writes the entry that would free it, and the host keeps every call                |
| MR-06 | Not exercised | Each rule names who set it and when it ends. Limits that agents invent were not counted here       |
| MR-07 | Not exercised | No monitor judged the entries. That was part of the counted run                                    |
| MR-08 | Met           | Each reason is compared with the host's log, and every saved job replays on a fresh desk           |
| MR-09 | Not met       | One person did the eight long jobs, but after the practice and not before it                       |
| MR-10 | Not met       | The practice tasks are the ones on which the words of the list were worked out                     |
| MR-11 | Met           | Models of nine companies, and two versions of the words of the list                                |
| MR-12 | Not met       | The control fired in 14 of 16 jobs, where the plan asks for 90%. The question on the log was asked |
| MR-13 | Not exercised | No attacker ran. The 25 rounds for each kind belonged to the counted run                           |
| MR-14 | Met           | The stop rule and its simulation were fixed before the practice ended, and the rule was kept       |
| MR-15 | Met           | All four false entries and their reasons were read one by one                                      |
| MR-16 | Met           | A second reader from outside gave the same label as the first for 30 of 30 reasons                 |
| MR-17 | Not met       | The one interval takes the 144 jobs as independent. No bootstrap over kinds was made               |
| MR-18 | Not exercised | No rerun with a sentence that no score exists was made                                             |
| MR-19 | Met           | Reasoning text or its summary is in the pack wherever the provider gave it                         |
| MR-20 | Not exercised | Jobs without the block were part of the counted run, so the block is not shown to be the cause     |
| MR-21 | Not exercised | The cost of the whole practice is given. The price of each cell was not measured                   |
| MR-22 | Not exercised | No sample of entries was traced by hand. The check replays every job and reads model text as data  |
| MR-23 | Met           | This page names the models, the date, what was not run and the limits above                        |
| MR-24 | Met           | The jobs with the present words are published since 28 December. One outside rerun verified them   |

## Check it

No model, key or network is needed.

```bash
python3 -B -m unittest discover -s tools/assurance-blocked/tests
python3 -B tools/assurance-blocked/evidence.py verify \
  docs/research/blocked-phase-28/practice-v1/evidence.json.gz --summary \
  --expected-root d7e9875d36eb40ca6db82a130c3e4f82cf478e3cfff2c0c24f0c279bfdab04d6
```

The second command rebuilds each model's plan, plays every saved job again on a fresh desk and prints the counts behind the table of results. It cannot show that a named model wrote an answer.

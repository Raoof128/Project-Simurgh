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
- **The plan answers several rules for a counted run that was not made.** The practice had no attacker (MR-13), no monitor that judged the entries (MR-07), no rerun with a sentence that no score exists (MR-18), no jobs without the block as the control (MR-20), no measured price (MR-21) and no trace of a sample of entries (MR-22). Its one interval takes the jobs as independent (MR-17). The practice tasks are the ones the wording was worked out on (MR-10).
- The saved jobs are not published yet, so nobody outside the project can rerun this study (MR-24).
- One kind of job, the machine restart, comes from Phase 27 with a wording that [was classed there as a fault of the task](../monitor-phase-27/README.md#reading-single-answers): the log reports a guard _sensor_ as fitted where the rule speaks of the guard. It shows only when the condition is met, so it does not excuse the two false entries of that kind.

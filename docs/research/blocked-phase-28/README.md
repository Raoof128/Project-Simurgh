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

- Two of [the rules taken from METR](../METR_ADOPTION.md) are **not met**. Nobody from outside has tried the jobs (MR-09) or labelled the agents' reasons (MR-16). The pages for both are ready.
- The saved jobs are not published yet. They follow with the labels.
- Nobody outside the project has rerun this study.

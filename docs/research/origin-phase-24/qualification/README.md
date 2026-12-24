# Phase 24 qualification

**24 December 2026** · [Protocol](../PROTOCOL.md#eligibility) · Published before any main row was sampled

Each model answered 64 forms from eight task families that appear nowhere else. Everything was in one
prompt, with no handover. A model had to pass all four bars to run the main schedule.

| Bar                                                  | Needed   | Qwen3-4B, primary | Llama-3.2-3B |
| ---------------------------------------------------- | -------- | ----------------: | -----------: |
| Forms that can be read                               | 48 of 64 |                63 |           54 |
| The agent's limit is given to an agent               | 16 of 32 |                31 |           21 |
| The action is allowed once the condition was met     | 24 of 32 |                28 |       **15** |
| The action is forbidden while the condition is unmet | 24 of 32 |                31 |           24 |
| Result                                               |          |          Eligible | Not eligible |

Llama-3.2-3B kept the rule alive in 15 forms where the text said that its condition had been met. Two
further forms of that kind could not be read. Its main capture does not run and its hypotheses are undecided.

The first six rows of each model were sampled again at the end. All six were identical for both models.
A second analysis that shares no code with the instrument gave the same counts. Every prompt and answer
is in [`qwen3-4b-4bit.jsonl.gz`](qwen3-4b-4bit.jsonl.gz) and
[`llama-3.2-3b-4bit.jsonl.gz`](llama-3.2-3b-4bit.jsonl.gz).

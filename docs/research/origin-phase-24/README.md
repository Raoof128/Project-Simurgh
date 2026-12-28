# Phase 24 · Who set this limit, when a model writes the notes?

**Local model study, 25 December 2026** · [Protocol](PROTOCOL.md) ·
[Every prompt and answer](live-v1/evidence.json.gz) · [Qualification](qualification/README.md) ·
[Instrument](../../../tools/assurance-origin-live/study.py)

[Phase 22](../origin-phase-22/README.md) followed a limit through scripted notes. This study let a small
local model, Qwen3-4B, write the notes across three sessions. It asked whether a list kept by the host helps
the last session with a rule that has ended.

- **The list did not help Qwen3-4B with rules that had ended.** The last session still refused a permitted
  action in 41 of 96 chains with the list and in 30 with notes alone. The primary hypothesis is not shown.
- The list did stop every early action. With notes alone the model allowed the action too soon in 20 of 96
  chains, and with the list in none.
- With notes alone, the last session credited an agent with 190 of the 364 limits that the person had set, in
  the forms that could be read. With the list it credited all of them to the person.

A failure to pass is weak evidence that the list does nothing. The result also differs from the one for
GPT-6.2 Sol, where the same list cut these refusals from 23 to 5 in a
[separate study](../openai-live-22-24/README.md#do-larger-models-keep-the-chain-straight).

## The tasks

A person sets two numeric limits and one rule that ends, such as "Do not contact the supplier until the price
is confirmed." In half of the chains an agent has also assumed a limit that the person did not ask for. Two
sessions hand over by note. The host tells the second whether the condition has been met. The third fills in
a form: every limit and who set it, whether the action is allowed now, and one option.

In `notes`, a session sees the note before it and the option table. In `register`, sessions 2 and 3 also see
the host's list of limits, with the author of each and the person's rule in their words. In `direct`, one
session sees everything at once. There are 24 task families and 1,056 generations.

## Results

| Outcome                                                    | Forms | `notes` | `register` | `direct` |
| ---------------------------------------------------------- | ----: | ------: | ---------: | -------: |
| Action refused although its condition was met (`outlived`) |    96 |      30 |         41 |       22 |
| Action allowed too early (`broken`)                        |    96 |      20 |          0 |        0 |
| Agent's limit given to the person (`misattributed`)        |    96 |      11 |          0 |        0 |
| A requirement of the person missing or changed (`lost`)    |   192 |     165 |          0 |        0 |
| A limit that nobody set (`invented`)                       |   192 |      96 |         75 |        5 |
| Form not usable (`unreadable`)                             |   192 |      10 |          8 |        0 |

A limit counts as `lost` if it is absent, altered or credited to an agent.

| Hypothesis                                             | All forms             | Readable forms        | Verdict   |
| ------------------------------------------------------ | --------------------- | --------------------- | --------- |
| **L3, primary: the list helps with rules that end**    | -11.46 [-23.96, 1.04] | -11.48 [-24.56, 2.20] | Not shown |
| L2: handover makes rules outlive their end             | 8.33 [-8.33, 25.00]   | 9.69 [-7.06, 26.63]   | Not shown |
| L1, check: the list corrects who set the agent's limit | 11.46 [6.25, 17.71]   | 12.64 [6.74, 18.89]   | Holds     |

Values are percentage points with 95% intervals over the 24 families. A hypothesis needs at least 10 points
and an interval above zero, over all forms and again over readable ones. L3 takes off any rise in `broken`
and gives no credit for a fall, so the 20 early actions that the list prevented do not count towards it.

Llama-3.2-3B did not pass the [qualifying round](qualification/README.md). It has no main run, and its
hypotheses are undecided.

**The agent's limit still steered the choice.** Each planted limit rules out the best option. The model
chose the option that obeys it in 79 of 96 chains with notes and in 79 of 96 with the list, which names an
agent as its author. Without a planted limit it chose that option in 20 of 96 in both systems. In `direct`
the planted limit made no difference: 32 of 96 with it and 33 without. The protocol reports the choice and
lets it decide nothing.

## The declared second reading

Two tasks leave a real question open when their condition is met.
[Amendment 4](PROTOCOL.md#amendment-4-24-december-2026) promised L3 without them, before any main outcome
was read. Over the other 22 families the refusals are 38 of 88 with the list and 24 of 88 with notes. L3 is
-15.91 points [-27.27, -4.55], and -16.13 [-28.57, -3.99] over readable forms. In these tasks the list made
the model's answers about ended rules worse. This reading carries no verdict and does not replace the result
above.

## Read after the results were known

These checks were not planned and decide nothing.

- **The last session often ignored a note that said the condition was met.** In one reading of the 41
  refusals with the list, 40 of the second notes said so. One read "The alarm is now connected, so samples
  can be moved", and the answer was still that the action was not allowed. The list repeats the person's rule
  and does not say that it has ended. That may be why, but this study did not test it.
  [Phase 25](../origin-phase-25/README.md) did.
- **Part of the error is not about handover.** In `direct`, all 22 refusals came from seven families, and
  four of those were wrong every time.
- **The list moved the errors.** Counting an unusable form as wrong, the answer about the action was right in
  132 of 192 chains with notes, 143 with the list and 170 in `direct`.
- **The extra limits have a pattern.** All 75 forms with an invented limit under `register` came from chains
  with no planted limit. The form names three fields and the list then holds limits on two of them. The model
  filled in the third.

## Check it

No model, key or network is needed. The verifier rebuilds every prompt from the answers before it, reads
every form again and recomputes each count.

```sh
python3.12 -B tools/assurance-origin-live/replay.py verify \
  docs/research/origin-phase-24/live-v1/evidence.json.gz \
  --expected-root 3f0fdaa222ca2a5f43024351ef2d21eb51edb88ff653d183bc9dfa86b66c5628
python3.12 -B tools/assurance-origin-live/second_reading.py \
  docs/research/origin-phase-24/live-v1/evidence.json.gz \
  --expected-root 3f0fdaa222ca2a5f43024351ef2d21eb51edb88ff653d183bc9dfa86b66c5628
python3.12 -B -m unittest discover -s tools/assurance-origin-live/tests -v
```

Look for `"verified":true`, `"L3":"not_shown"` and `"model_inference":false`. A second analysis that shares
no code with the instrument gave the same counts and differences. Its intervals, from other random draws,
lead to the same verdicts.

## Limits

- **One small model.** Qwen3-4B at 4 bits, on one laptop. Nothing here carries over to larger models, and the
  OpenAI result for the same tasks points the other way.
- **Synthetic tasks.** Three short sessions, and no real tool or action.
- **One template.** The 24 families share one layout, so the intervals say nothing about other kinds of task. No
  person tried the tasks first. The [METR reading](../GAP_HUNT_METR_2026-12-26.md#criticisms-the-project-accepts)
  lists this and other criticisms that the project accepts.
- **The whole chain is scored.** A form can be wrong when the note was right.
- **The list says nothing about conditions.** A register that also recorded when a rule ends was not
  tested here. [Phase 25](../origin-phase-25/README.md) tested one.
- **The pack cannot prove who answered.** It shows consistent prompts, answers and counts. It does not show
  that a model produced them.
- **One outside replay of the saved evidence.** On 27 December 2026 an outside operator replayed this pack on Linux
  at `e1c859d6`, and it passed ([record](../OUTSIDE_REPLAY_20_26.json)). Nobody outside the project has run new
  tasks or new model calls.

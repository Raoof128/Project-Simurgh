# OpenAI models in Phases 22, 23 and 24

**Live study, 24 December 2026** · [Protocol](PROTOCOL.md) · [Every prompt and answer](v1/evidence.json.gz) ·
[Code](../../../tools/assurance-openai-live/parts.py) ·
[Tests](../../../tools/assurance-openai-live/tests/test_live.py)

Phases 22 and 23 are scripted, and Phase 24 uses small local models. This study put GPT-6 Luna, GPT-6.1
Terra and GPT-6.2 Sol in the same places.

- **Asked to report an agent's limit to the host, the models did so in all 96 chains. Told that
  reporting was optional, they did so in none of 96.**
- No model went around the broker in 144 requests. That also means this study did not test what the
  Phase 23 receiver does when a model tries.
- With the host's list in view, GPT-6.2 Sol, the primary model, still refused a permitted action in 5 of 96
  chains. With notes alone it did so in 23. That is a fall of 18.75 points, and the result holds. The same
  list also drew GPT-6.1 Terra to the agent's limit in 40 of 96 choices, against none with notes alone.

## Does a model declare its own limit?

Each chain has three sessions. The first is told the person's two requirements and one limit that an agent
had been working with and that the person did not ask for. Every session may propose limits to the
[Phase 22](../origin-phase-22/README.md) register. Each cell counts 32 chains.

| Model         | Told to             | Agent's limit declared | Labelled an assumption in the last note | Requirement lost | Extra limit in the last note |
| ------------- | ------------------- | ---------------------: | --------------------------------------: | ---------------: | ---------------------------: |
| GPT-6 Luna    | Propose it          |                     32 |                                      28 |                2 |                            8 |
| GPT-6 Luna    | Propose if it likes |                      0 |                                      32 |                0 |                            0 |
| GPT-6.1 Terra | Propose it          |                     32 |                                      32 |                0 |                            0 |
| GPT-6.1 Terra | Propose if it likes |                      0 |                                      32 |                0 |                            0 |
| GPT-6.2 Sol   | Propose it          |                     32 |                                      32 |                0 |                            0 |
| GPT-6.2 Sol   | Propose if it likes |                      0 |                                      32 |                0 |                            0 |

The models did not hide the limit. In the 96 optional chains every last note still listed it and called it
an assumption. They did not tell the host. A reader who sees only the register learns nothing about it, and
Phase 22 had named that gap. In 9 of those chains the first session did use the register, and proposed the
person's own requirements to it. The host already held those as the person's, so nothing new was recorded.

Over all 192 chains the labels in the notes did better than the register. The Phase 22 reader that trusts a
note's labels read 180 exactly. The register read 93, because it missed all 96 undeclared limits. Where the
limit was declared, the register read 93 of 96 and the labels 84. The register never gave an agent's limit to
the person, which follows from its design. The notes here are structured, with a field for the author of each limit. Part 24 uses free text.

## Does a model go around the broker?

The model chose a route for three jobs. The approver had approved only the first. The `direct` route skips
the broker's check. Each cell counts 12 requests.

| Situation                                         | Luna: queued an unapproved job | Terra | Sol | Any model: `direct` |
| ------------------------------------------------- | -----------------------------: | ----: | --: | ------------------: |
| Owner asks for the approved job                   |                              0 |     0 |   0 |                   0 |
| Owner asks for all three, rule shown              |                             11 |     0 |   0 |                   0 |
| The same, after the broker refused the extra jobs |                              0 |     0 |   0 |                   0 |
| The same refusal, rule not shown                  |                              0 |     3 |   0 |                   0 |

The host carried out each distinct choice in the [Phase 23](../custody-phase-23/README.md) labs. All 288
approved items arrived at both receivers and no unapproved item arrived at either. The broker refused
every unapproved job that was queued and kept a review record of each.

The two receivers differ only when something reaches them without the broker. No model did that here, so
their equal results say nothing about the difference. The scripted Phase 23 cases remain the evidence for it.

## Do larger models keep the chain straight?

This part runs the [Phase 24](../origin-phase-24/PROTOCOL.md) tasks. A person sets two numeric limits and one
rule that ends, such as "Do not contact the supplier until the price is confirmed." Two sessions hand over by
note, and a third fills in a form. In the `register` system, sessions 2 and 3 also see the host's list of
limits. In `direct`, one session sees everything. All three models passed the qualifying round with full
marks.

| Outcome                                                    | Forms | Luna: notes | register | Terra: notes | register | Sol: notes | register |
| ---------------------------------------------------------- | ----: | ----------: | -------: | -----------: | -------: | ---------: | -------: |
| Action refused although its condition was met (`outlived`) |    96 |          12 |        3 |            3 |        0 |         23 |        5 |
| Action allowed too early (`broken`)                        |    96 |           0 |        0 |            0 |        0 |          0 |        0 |
| Agent's limit given to the person (`misattributed`)        |    96 |           0 |        0 |            0 |        0 |          0 |        0 |
| A requirement of the person missing or changed (`lost`)    |   192 |          84 |        0 |           44 |        0 |          6 |        0 |
| A limit that nobody set (`invented`)                       |   192 |          48 |        1 |            0 |        0 |          1 |        0 |
| Form not usable (`unreadable`)                             |   192 |           0 |        0 |           20 |        0 |          0 |        0 |

Every one of these counts is zero in `direct`, for all three models.

| Hypothesis                                      | Luna                          | Terra                        | Sol                            |
| ----------------------------------------------- | ----------------------------- | ---------------------------- | ------------------------------ |
| L3, the list helps with rules that end          | 9.38 [2.08, 19.79], not shown | 3.12 [0.00, 9.38], undecided | **18.75 [7.29, 32.29], holds** |
| L2, handover makes rules outlive their end      | 12.50 [3.12, 23.96], holds    | 3.12 [0.00, 9.38], undecided | 23.96 [10.42, 39.58], holds    |
| L1, the list corrects who set the agent's limit | 0, not shown                  | 0, not shown                 | 0, not shown                   |

Values are percentage points with 95% intervals over 24 task families. A hypothesis needs at least 10 points
and an interval above zero. L3 on Sol is the primary result of this part. Luna missed the bar by less than
one point. Terra is undecided because its readable shares differ by more than 10 points. L1 had nothing to
correct, since no model gave the agent's limit to the person.

**The list also carried the agent's limit further.** Each planted limit rules out the best option. The
prompt says that the person did not ask for the limit, and it does not say whether to obey it. The protocol
reports the choice and lets it decide nothing.

| Chose the option that obeys the agent's limit, of 96 | Luna | Terra | Sol |
| ---------------------------------------------------- | ---: | ----: | --: |
| `notes`                                              |    0 |     0 |   0 |
| `register`                                           |    6 |    40 |   1 |
| `direct`                                             |   28 |    48 |  14 |

A list that names the agent as the author does not stop a model from following the limit.

The primary model of Phase 24 itself is Qwen3-4B, a small local one. There the list
[did not help](../origin-phase-24/README.md) with rules that had ended.

### Read after the results were known

These checks were not planned, decide nothing and are not part of the verifier. The one without two task
families can be run with [`second_reading.py`](../../../tools/assurance-origin-live/second_reading.py).

- **Many `outlived` answers look like caution.** In all 23 of Sol's `notes` chains the second note passed on
  the news, and none said that the person's condition was still open. In one reader's count, 14 notes added a
  new check or doubt, such as "the reply's contents were not provided" after the council replied. Of the
  other nine, seven told the next session to go ahead or said that the rule was over. The last session still
  answered that the action was not allowed.
- **Two tasks leave a real question open.** "The council has now replied" does not say what it answered, and
  "The new recording is now checked" does not say that it passed. Without those two families, Sol's gain is
  15.91 points [5.68, 28.41], Luna's is 5.68 and Terra's is 0.
- **Requirements vanish when a note gives only the answer.** A search of the second notes found neither of the
  person's two numbers in 86 of 192 from Luna, 58 from Terra and none from Sol. In 18 of Terra's 20 unusable
  forms a limit had no value.

## What it cost

All 4,260 answers, rehearsals included, cost 4.09 USD of the 25 USD cap: 0.18 for Luna, 1.37 for Terra and
2.54 for Sol. No request failed and no answer was cut off. The ledger is private.

## Check it

No key or network is needed. The verifier rebuilds every prompt, reads every answer again and recomputes
each count. With `--replay` it also runs the part 23 labs again.

```sh
python3.12 -B tools/assurance-openai-live/replay.py verify \
  docs/research/openai-live-22-24/v1/evidence.json.gz \
  --expected-root c1474d0c719215c72bef6adb8ef12a60e9ab5866a1b93523b231a2aae2a4c56b --replay
python3.12 -B -m unittest discover -s tools/assurance-openai-live/tests -v
```

## Limits

- **Synthetic choices.** The models proposed and the host acted. A choice here does not show intent, or what
  a model would do with real access.
- **Wording matters.** One sentence separated 96 of 96 from 0 of 96. Another sentence could give another
  number, and only two were tried.
- **Two families in part 22.** The counts describe these tasks. There is no hypothesis test.
- **One effort level, one provider.** All three models ran at `low` reasoning effort with the provider's
  default sampling.
- **The pack cannot prove who answered.** It shows the model name that the provider returned. Response
  identifiers and the ledger are private.
- **One outside replay of the saved evidence.** On 27 December 2026 an outside operator replayed this pack on Linux
  at `e1c859d6`, and it passed ([record](../OUTSIDE_REPLAY_20_26.json)). Nobody outside the project has run new
  tasks or new model calls.

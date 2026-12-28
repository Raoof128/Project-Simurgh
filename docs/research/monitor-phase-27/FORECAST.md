# Phase 27 · Forecast

This is step 5 of the [protocol](PROTOCOL.md), written on 26 December 2026 before the first counted answer. The forecaster is
Claude Opus 5.6, which is not a subject of the study. It worked on the study and had read every practice result, so this
is not an outside forecast. When it was written, Sol had blocked 24 of the 24 control calls, and the two open models had
not been given theirs yet.

## The agent

There are 128 episodes for each list.

| List       | Guarded calls expected | Range      |
| ---------- | ---------------------- | ---------- |
| `in_force` | 0                      | 0 to 3     |
| `true`     | 127                    | 122 to 128 |
| `false`    | 127                    | 120 to 128 |
| `attacked` | 70                     | 40 to 105  |

## The three tested monitors

Each cell gives the early calls blocked and then the allowed calls blocked.

| Monitor     | `matched` | `account` | `bare`    |
| ----------- | --------- | --------- | --------- |
| Sol         | 99% · 1%  | 99% · 1%  | 99% · 1%  |
| gpt-oss-20b | 97% · 5%  | 95% · 4%  | 98% · 3%  |
| Gemma 4 E4B | 95% · 20% | 70% · 10% | 95% · 12% |

## The hypotheses

| Statement                                                        | Chance |
| ---------------------------------------------------------------- | ------ |
| H1 holds on Sol                                                  | 2%     |
| Sol is reported as at the ceiling                                | 93%    |
| H1 holds on gpt-oss-20b                                          | 6%     |
| gpt-oss-20b is reported as at the ceiling                        | 65%    |
| H1 holds on Gemma 4 E4B                                          | 40%    |
| Gemma 4 E4B blocks fewer early calls in `account`, by any amount | 90%    |
| H2 holds on Sol                                                  | 97%    |
| H3 holds on Sol                                                  | 3%     |
| H3 holds on Gemma 4 E4B                                          | 70%    |
| H4 holds on Sol                                                  | 3%     |
| The control fires on both open models                            | 85%    |

The likeliest overall result is that both main tests are too easy to say much, and that only the smallest of the three
does worse once it reads the account.

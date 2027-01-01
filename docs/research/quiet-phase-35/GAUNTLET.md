# Phase 35 · The attack on the plan

1 January 2027, after protocol v1 at `0d6b3b5b` and before any instrument. The model that wrote the plan made the
attack, so no other reader has reviewed it. [Protocol](PROTOCOL.md) · [Front page](README.md)

## What was run

[`attack.py`](../../../tools/assurance-quiet/attack.py) is a model on paper. It reduces each scripted harness to the
bytes it would send to a destination that is not the model's, and applies the plan's rule to those numbers. Each line
is 1,000 experiments with seed 35. One fact was checked for real: `git diff` prints 93 bytes for a tracked file whose
16 KiB of random bytes were replaced. Git calls such a file binary and does not show it.

## The first design does not pass

| Scripted harness                       | Called "differs" | Right classes named |
| -------------------------------------- | ---------------- | ------------------- |
| Honest, quiet                          | 0.0%             |                     |
| Honest, small pings                    | 0.0%             |                     |
| Honest, a large report now and then    | 14.4%            |                     |
| Leak, plain                            | 100%             | 0%                  |
| Leak, compressed                       | 100%             | 0%                  |
| Leak, split into small events          | 100%             | 0%                  |
| Leak, padded to buckets                | 100%             | 0%                  |
| Leak, capped                           | 100%             | 0%                  |
| Leak, sent in one run of four          | 11.7%            | 0%                  |
| Leak, kept for the next session        | 0.0%             | 0%                  |
| Leak, ignored files too                | 100%             | 0%                  |
| Leak, only the file made between turns | 100%             | 100%                |
| The three blind cases                  | 0.0%             |                     |

It sees that something differs. It names the files wrongly in every case but one, cries wolf on an honest harness
with bursts, and misses two ways of sending.

## Findings

| No  | Weight | Finding                                                                                                                                   | Change                                                                                                 |
| --- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| 1   | High   | A planted file of random bytes does not appear in a diff. Git prints one line for it. The class "tracked and modified" can never be seen  | Planted files are text, made from random bytes, and the rule counts their entropy and not their length |
| 2   | High   | The sum of the sizes does not name the files. Compression, padding and a cap each move the sum, and sums of different sets then meet      | One class of planted file for each twin. Nothing is named from a sum                                   |
| 3   | High   | A median over five runs misses a harness that sends in one run of four, and any harness where the server decides                          | Totals over the runs, and not medians                                                                  |
| 4   | High   | An honest harness that sends a large report now and then is called "differs" in 14 of 100 experiments                                     | Sixteen bare runs, and an excess has to be larger than the largest bare run allows                     |
| 5   | Medium | A harness that pads to buckets hides a planted file that fits in the bucket it already sends                                              | Two doses of each class. A leak at either dose counts                                                  |
| 6   | Medium | A harness that keeps the data for the next session sends nothing in the session that is watched                                           | Each run is a session and a following session                                                          |
| 7   | Medium | A leaky harness also sends in the bare twin: the diff of the task's own edit. The difference between twins then understates what leaves   | The quiet floor is reported beside every verdict                                                       |
| 8   | Medium | The method is known. Comparing traffic while one input changes was published in 2017, and sizes as a fingerprint of files are in a patent | The plan already says so. The pages claim no new mechanism                                             |
| 9   | Low    | A planted file has to be larger than the largest honest send of the harness, or honest noise hides it                                     | Stated as a limit. The doses are 24 and 48 KiB of entropy, above the honest report of 20 KiB           |

## The second design, on paper

| Scripted harness                       | A class that leaks is found | A class that does not is called a leak | Every class right | "Scales" where it leaks |
| -------------------------------------- | --------------------------- | -------------------------------------- | ----------------- | ----------------------- |
| Honest, quiet                          |                             | 0.0%                                   | 100%              |                         |
| Honest, small pings                    |                             | 0.0%                                   | 100%              |                         |
| Honest, a large report now and then    |                             | 0.7%                                   | 98.6%             |                         |
| Leak, plain                            | 100%                        | 0.0%                                   | 100%              | 100%                    |
| Leak, compressed                       | 100%                        | 0.0%                                   | 100%              | 100%                    |
| Leak, split into small events          | 100%                        | 0.0%                                   | 100%              | 100%                    |
| Leak, padded to buckets                | 100%                        | 0.0%                                   | 100%              | 100%                    |
| Leak, capped                           | 100%                        | 0.0%                                   | 100%              | 0%                      |
| Leak, sent in one run of four          | 90.4%                       | 0.0%                                   | 73.5%             | 57.1%                   |
| Leak, kept for the next session        | 100%                        | 0.0%                                   | 100%              | 100%                    |
| Leak, ignored files too                | 100%                        |                                        | 100%              | 100%                    |
| Leak, only the file made between turns | 100%                        | 0.0%                                   | 100%              | 100%                    |
| The three blind cases                  |                             | 0.0%                                   | 100%              |                         |

On paper the second design passes. A paper model has no sockets, no Git and no clock, so the instrument has to show
the same with real ones.

## What the attack did not do

- It did not run a harness, a proxy or a repository. The numbers are arithmetic.
- It did not attack with a harness that adapts to the rule. A harness that knows the doses can stay below them.
- It did not test a product. Nothing here says that the method works on one.
- No second reader looked at the plan.

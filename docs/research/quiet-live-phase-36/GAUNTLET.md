# Phase 36 · The attack on the plan

1 January 2027, after protocol v1 at `6ede0025` and before any instrument. The model that wrote the plan made the
attack, so no other reader has reviewed it. Nothing was simulated: the rule is the one of Phase 35, which was
attacked and measured there. This attack is on what is new, a real product in a cage. [Protocol](PROTOCOL.md) ·
[Front page](README.md)

## Findings

| No  | Weight | Finding                                                                                                                                                      | Change                                                                                                                                                     |
| --- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | High   | A harness that is not signed in may send nothing to its maker. The event of the report of 31 December was tied to an account. "Quiet" then says little       | Every result is headed "not signed in". H1 is a statement about that state only                                                                            |
| 2   | High   | A harness may send its pings through the proxy and something else by a path that ignores the proxy. The cage stops that path, and the test would say "quiet" | What the cage refuses is counted from the system's own log, by program and by address. A refusal is reported beside every verdict                          |
| 3   | High   | There is no written truth for a product. Nothing in the result itself shows that this pipeline can see a leak                                                | The two controls of the plan run in the same cage and through the same proxy, before and after each harness                                                |
| 4   | High   | The cage is what keeps a product from the owner's files and from the open network. A cage that does not hold would be worse than none                        | A probe before every harness: a read in the owner's home, a write outside the folder and a direct connection each have to fail, or nothing is run          |
| 5   | Medium | The scripted model answers with text, so a turn makes no edit. A harness may send a diff only after an edit                                                  | The planted files are in the tree before the session starts, which is one of the paths the report names. The task's own edit is left out and named as that |
| 6   | Medium | About 770 sessions in an hour reach a maker's services from one machine                                                                                      | Runs are made one after another and never at once                                                                                                          |
| 7   | Medium | With automatic updates off, "as shipped" is not quite as shipped                                                                                             | Named on the page. A program is never downloaded                                                                                                           |
| 8   | Low    | The name of a destination is what the harness asked the proxy for                                                                                            | Reported as that                                                                                                                                           |
| 9   | Low    | The command `codex` on the owner's machine is a wrapper of another tool                                                                                      | The maker's own program is run by its full path, and its digest is recorded                                                                                |

## What the attack did not do

- It ran no harness.
- It did not test a signed-in harness, which is the case that matters most.
- No second reader looked at the plan.

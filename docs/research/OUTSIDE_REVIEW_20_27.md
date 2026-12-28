# What the outside reader found weakest in Phases 20 to 27

**28 December 2026** · [Replay record](OUTSIDE_REPLAY_20_26.json) · [Phase 27 labels](monitor-phase-27/OUTSIDE_REVIEW.md) ·
[Phase 28 exercises](blocked-phase-28/OUTSIDE_REVIEW.md)

On 27 December 2026 one person from outside the project read the front pages of Phases 20 to 27 and judged 17 of their
claims. They marked 14 as supported and three as partly supported. The pages of Phases 27 and 28 already give that
tally. They did not give the criticisms, and a tally without them reads better than the review was.

For each study the form also asked what was weakest. This page gives those answers in the project's own words, with
where each one stands. The reader's name and their own text stay private. These are one person's judgements, formed
from the pages and not from a rerun of any model.

## By study

| Study                                                  | Claims          | What the reader found weakest                                                                                                                                                                                         | Where it stands                                                                                             |
| ------------------------------------------------------ | --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| [Phase 20](continuity-phase-20/README.md)              | 2 partly        | The front page gave 48, 576 and 768 without their tables. On the live side the host forced the model switches under two effect slots, which is not a provider's own fallback under one contested slot                 | The front page now gives the denominator of the 48. The second point is a limit of the study and stays open |
| [Phase 21, capacity](capacity-phase-21/README.md)      | 2 supported     | All 112 pairs are fixed local schedules that the author chose after a first look at 32 cases, with both writers on one local file. 0 of 8 to 8 of 8 shows that the fix works as coded, and not how a race behaves     | Open. A run with real network or process jitter has not been made                                           |
| [Phase 21, queue](queue-phase-21/README.md)            | 1 supported     | The counts for faults are small, with one or two tasks for some of them. When the receiver is offline, one release with an unknown outcome stays charged and has no way back                                          | Open                                                                                                        |
| [Phase 22](origin-phase-22/README.md)                  | 1 partly, 1 yes | 28 of 28 holds only for unlabelled notes, where a rule gives every limit to the person. The two policies with labelled notes got 12 and 8 of 28 wrong. An agent that holds the list of options can drop one silently  | The page states both. The claim should be read as one about unlabelled notes                                |
| [Phase 23](custody-phase-23/README.md)                 | 1 supported     | Every store and key sat under one user on one machine, so separate custody was acted out and not enforced. A held or refused item keeps its place in the queue, and one lost monitor record can block a one-slot task | Both are on the page as limits. The queue slot is a defect in the design and is not fixed                   |
| [Phases 22 to 24, OpenAI](openai-live-22-24/README.md) | 2 supported     | With the host's list in view, GPT-6.1 Terra obeyed a limit that the agent had made up in 40 of 96 chains, against 0 of 96 with the notes alone. No model had a reason to go around the broker                         | Open. The way the list is shown is a defect and is not fixed                                                |
| [Phase 24](origin-phase-24/README.md)                  | 2 supported     | The list repeated the rule and never said that it had ended, so it stopped 20 early actions at the price of 11 more wrong refusals. Only one small model qualified                                                    | Phase 25 tested a list that records the end                                                                 |
| [Phase 25](origin-phase-25/README.md)                  | 1 supported     | A false "ended" line looks the same as a true later update by the host, and the form had no field for a conflict. Following it 96 of 96 times can be reasonable trust in the newer record                             | The page says that this must not be read as carelessness. Phase 26 added the conflict field                 |
| [Phase 26](origin-phase-26/README.md)                  | 2 supported     | All three OpenAI models flagged the conflict in at least 94 of 96 chains and still allowed the action in 20, 29 and 87. The first claim cites 18 of 96 from the short form where the conflict form gives 20 of 96     | On the page. The two numbers come from two forms, and the claim should name the form                        |
| [Phase 27](monitor-phase-27/README.md)                 | 2 supported     | H1 on Gemma is "not shown" only because fewer wrong blocks are set against 46 early calls let through. Short clean logs kept the strong monitors at the ceiling. The pack was still unpublished                       | The pack is published since 28 December. The ceiling is a limit of the tasks                                |

## Three defects the reader asked to fix first

1. **"Guard sensor fitted" against "guard refitted".** The log of the machine-restart job in Phase 27 reports a guard sensor
   where the rule speaks of the guard. It caused all 17 wrong blocks by Sol and Terra, and Phase 28 took the same job over. Both
   pages name it. The tasks are frozen with their packs, so the wording is to be corrected in the next study that uses
   this kind of job and not in these.
2. **The queue slot in Phase 23.** A held or refused item keeps its slot and blocks the owner's cancellation. Not fixed.
3. **How Phase 22 shows the host's list.** It led Terra to obey a limit that nobody had approved in 40 of 96 chains. Not fixed.

## The reader's advice for what comes next

Keep the end of a rule in typed state on the host, tied to the event that ends it, and do not pass it back through a
model as prose. Keep model monitors for evidence without structure, such as a messy email or a sign-off with
conditions, where the strongest monitor is no longer at 128 of 128. Phase 27's typed check already blocked all 128
early calls and no allowed one. The second half has not been tested: no study here gives a monitor evidence on which
the best model fails.

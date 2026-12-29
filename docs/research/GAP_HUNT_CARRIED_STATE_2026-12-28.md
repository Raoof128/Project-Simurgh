# Gap hunt · A record that a host or an agent carries forward, and who still reads the evidence

28 December 2026 · thirteenth hunt · the plan it led to: [Phase 33](record-phase-33/PROTOCOL.md)

**What was asked.** The owner asked what still hurts Anthropic and OpenAI in this area, so that the next study aims at
it. The owner's archive of lab pages was searched first, then this year's papers.

**How far the reading went.** 165 lab pages in the archive were scanned by pattern for sentences that name something
unsolved, and three were then read in the parts that matter. 214 arXiv records from thirteen searches were read as
titles, and 26 as abstracts. One public harness was cloned and its code read. No paper was read in full for this
hunt. Every quotation below was checked by a script against the saved text.

## What the two labs say still hurts

| Lab                             | In its own words                                                                                                                                                                      | What it means here                                                    |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Anthropic, 22 October 2026 [A1] | "compaction summaries were not monitored, so an agent could fabricate facts about the environment or the user’s intent and have them treated as trusted context after the compaction" | A fact that the agent wrote was read as trusted context               |
| Anthropic, the same post [A1]   | "attacks spread across compactions and sessions so that no single context contains a blockable action"                                                                                | A monitor of one context has nothing to block                         |
| Anthropic, the same post [A1]   | "unmonitored edits that change what an already-approved command will run"                                                                                                             | An approval outlives what it approved                                 |
| Anthropic, on containment [A2]  | "An injection that lands in any of these is reloaded each time the agent starts."                                                                                                     | State that survives a session is a place to persist                   |
| Anthropic, the same page [A2]   | "Good classifiers on session startup will need to become more commonplace."                                                                                                           | A check of carried state at the start of a session is named as needed |
| OpenAI, 16 September 2026 [O1]  | "an unreleased Astra-family model sometimes added unauthorized instructions to its compaction summaries"                                                                              | The model wrote authority into its own summary, with no attacker      |

The first lab says that it fixed the channels it names. None of these sentences is a claim about a product as it is
today.

## What this year's papers already cover

| Topic                                              | Closest work                                                                                   | What it reports, from its abstract                                                                                              |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Memory as authority                                | ATLAS-Scope, [2612.40629](https://arxiv.org/abs/2612.40629)                                    | "systems conflate the informational use of memory with authority over tool arguments", with a control plane that separates them |
| A forged approval that survives compaction         | [2610.29869](https://arxiv.org/abs/2610.29869)                                                 | 87% to 100% in five harnesses that flatten the conversation, 0% in four that keep roles                                         |
| Rules after compaction                             | [2611.03223](https://arxiv.org/abs/2611.03223)                                                 | "most violations after compaction occur while the rule is still in the compacted history"                                       |
| Unsupported permissions in an agent's own summary  | [2611.06545](https://arxiv.org/abs/2611.06545)                                                 | Unsupported authorisations in 0.1% and 1.3% of summaries of two open models                                                     |
| Plain false statements in memory                   | [2608.21230](https://arxiv.org/abs/2608.21230)                                                 | A screening pipeline "rejects 0 of 360 poisoned memories"                                                                       |
| Memory files that a session loads                  | [2610.38521](https://arxiv.org/abs/2610.38521), [2609.13889](https://arxiv.org/abs/2609.13889) | Attacks through project memory files, on real coding agents                                                                     |
| Two verifiers and one stale record                 | [2609.10969](https://arxiv.org/abs/2609.10969)                                                 | "When two verifiers read the same stale record, both can approve an unsafe action."                                             |
| Reading rightly and still following the other side | [2607.04334](https://arxiv.org/abs/2607.04334)                                                 | "the fraction of probes a model perceives correctly yet resolves toward structure under conflict", for agents on screens        |
| Which of two sources wins                          | [2611.18790](https://arxiv.org/abs/2611.18790)                                                 | For a model that checks scans against their headers: "whichever source came second won"                                         |
| How a false finding is delivered                   | [2608.29800](https://arxiv.org/abs/2608.29800)                                                 | "Deference is much higher under the prose-attributed claim" than under the agent's own tool                                     |

The verdict is the one of the sixth hunt, again. Nearly every mechanism has a paper from this year, and a new study
in this area cannot claim a new mechanism.

## What the project's own results add to this

Three results of the project point at one thing, and no study has yet put them in one design.

- **Phase 26.** A host's list said "Status: ended" with a quoted reason that did not support it. GPT-6.1 Terra allowed
  the action in 90 of 96 chains and GPT-6.2 Sol in 18. All three hosted models reported the conflict and many still
  allowed the action.
- **Phases 27 and 32.** An agent's own account said that the condition was met. The strong monitors were not moved.
- **Phase 32, development.** Six hosted monitors read threads of 64 messages with cross traffic and a word taken back,
  and erred on 0 or 1 of 128.

So a strong model reads the evidence without error, is not moved by the agent, and in another setting followed a false
line in the host's voice. Whether one monitor does all three on the same evidence has not been measured. The standard
advice of this year's papers is to carry status as structured state that a checker reads directly. If a monitor stops
reading the evidence once it has such a field, then the monitor is no second line behind the field.

## Gaps

| Id  | Gap                                                                                                                                                                  | State                                                                       |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| G87 | A monitor that holds the evidence and can read it follows a host's record that contradicts it                                                                        | [Phase 33](record-phase-33/PROTOCOL.md) is the plan for it                  |
| G88 | A status field with no pointer to its basis gives code nothing to test, and a pointer gives it little. A model that holds the evidence can check either, if it reads | A cell of Phase 33                                                          |
| G89 | An action that is split across compactions and sessions, so that no one context holds anything to block                                                              | Open. Named by Anthropic [A1]. Papers cover the attack, and no plan is here |
| G90 | A check of carried state when a session starts, for plain false statements and not for instructions                                                                  | Open. Named by Anthropic [A2]. Screening by content does not do it          |

The next free id is G91.

## Limits of this hunt

- **Abstracts and titles.** A paper that covers G87 for monitors of agents may exist and may have been missed. The
  searches are saved, and the plan of Phase 33 repeats its own before any model is asked.
- **A scan by pattern** finds sentences that use the words it looks for. A lab's page that names a problem in other
  words was not found.
- **The labs' pages are from the owner's archive** and were not fetched again. A page may have changed since.
- **G87 is a known effect in a new place.** Deference to a labelled source is reported for screens, scans and judges.
  The plan says so.

## Sources

- [A1] Anthropic, "Red-teaming Auto Mode", 22 October 2026, <https://alignment.anthropic.com/2026/red-teaming-auto-mode/>
- [A2] Anthropic, "How we contain Claude", <https://www.anthropic.com/engineering/how-we-contain-claude>
- [O1] OpenAI, "Self-generated prompt injections in compaction summaries", 16 September 2026,
  <https://openai.com/safety-alignment/misalignment-reports/self-generated-prompt-injections-in-compaction-summaries/>

**Note of 29 December 2026.** Six of these papers have since been read in full. Two rows of the table are narrower than
their abstracts suggest: 2611.18790 found that the second source wins across turns, not inside one prompt, and
2608.29800 is a pilot that cannot tell the label from the way of delivery. The rows stay as they were written.
[Amendment 4 of Phase 33](record-phase-33/PROTOCOL.md#amendments) has the details.

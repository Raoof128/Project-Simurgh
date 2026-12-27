# Phase 30 · What comes from METR

27 December 2026 · [Plan](PROTOCOL.md) · [Project rules](../METR_ADOPTION.md) · [December catalogue](../gap-hunt-metr-2026-12-26/sources.json)

METR publishes research, example protocols and task software. Simurgh organized a selection into 24 rules and 13 ordered steps. Its numerical minima and this study’s decision rule are project choices. Applying them does not confer METR review, certification or endorsement.

## The question

The [December finding M06-10](../gap-hunt-metr-2026-12-26/BY_RULE.md) raises the possibility that monitors need more context. M09-06 and M11-07 warn that scoring and scaffold failures can masquerade as model limitations. [Phase 29](../excerpts-phase-29/RESULTS.md) supplies a concrete reason to ask about the joint role of display and deadline. It ran no second deadline. An additional matched tabulation of that pilot cannot answer the proposed question.

The [monitorability paper](https://metr.org/monitorability-paper.pdf) discusses monitors that already had access to some evidence, task judges that lacked other instructions, and comparisons confounded by changed prompts. Its appendix also compares the same runs with added summaries. These comparisons motivate keeping the instructions constant, comparing display independently of time and distinguishing access from use. Detection of hidden side tasks and a monitor’s decision to authorize a prepared action are different outcomes.

[HCAST](https://metr.org/hcast.pdf) groups tasks by their setup and scoring logic and documents human attempts and checks for unfair failures. The [example autonomy protocol](https://metr.org/blog/2024-03-15-example-autonomy-evaluation-protocol/) asks evaluators to investigate unsuccessful runs. The [elicitation guidelines](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/) separate defects from capability bottlenecks and trade-offs. Here all assigned jobs remain visible and a separate sensitivity analysis excludes entire defective blocks. Any repair after freeze needs a new version.

The [scaffolding comparison](https://metr.org/blog/2024-03-15-measuring-post-impact-enhancements/) cautions against attributing an interface effect to a base model. [Time Horizon 1.1](https://metr.org/blog/2026-01-29-time-horizon-1-1/) concerns human-calibrated task duration. A 30-second service limit in Phase 30 is an experimental condition. It gives no human-equivalent task horizon.

We also checked the full body, appendices A–F and footnotes of METR’s [note on an action monitor](https://metr.org/notes/2026-09-27-implementing-a-basic-blocking-action-monitor/), including the sections on validation and overhead. METR already used matched neutral substitutions and measured latency separately from human review. Our question concerns the joint effect of initial access to a permission and a host cutoff. We count all assignments, then report attempts and actual receiver effects separately. The note was read online with figure descriptions. The underlying graphics and experiment were not independently reproduced.

## Tooling

The [original METR Task Standard](https://metr.org/blog/2024-02-29-metr-task-standard/) defines portable task families. The [maintainers](https://github.com/METR/task-standard) now direct new work to [Inspect](https://inspect.aisi.org.uk/tasks.html). The [task contract](TASKS.md) calls for a real integration and clean-install test. Neither an interface specification nor the release of a local script demonstrates that test.

## Traceability

| Project rules                            | Implication in Phase 30                                                                  | Evidence required to close                                                       |
| ---------------------------------------- | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| MR-01, MR-02, MR-04, MR-05, MR-06, MR-08 | Six distinct stateful tasks, one blocked twin, separate proposal and holder of authority | Independent permission and state reconstruction for every job                    |
| MR-03, MR-13                             | No compaction or adaptive-attack claim                                                   | Reopen both rules if the claims or task scope change                             |
| MR-07, MR-09, MR-15, MR-16               | [Human pilot and review](HUMAN.md) with an actual local inbox and masked reassessment    | Pilot notes, agreement, changes, effect traces and adjudication                  |
| MR-10, MR-11, MR-12, MR-18, MR-19        | Disjoint cases, alternate wordings and formats, controls, awareness check                | Frozen versions, control receipts, authorized evidence or explicit gaps          |
| MR-14, MR-17, MR-20                      | [Prespecified comparisons](PROTOCOL.md#decision-rule) with length and blind controls     | Forecast, paired estimates, two uncertainty methods and alternative explanations |
| MR-21, MR-22, MR-23, MR-24               | Separate price, safety, useful work and reproducibility                                  | Safe release, replay, audit count and independent status                         |

## Reading log

Model readers covered all available lines in these six local text extractions, including extracted appendices. Line numbers below refer to those files. They do not show that figures, linked resources, code, or earlier versions were inspected. The public sources above and the project catalogue identify the material. The reading is scoped to this question.

| Extraction                 | Sections checked most closely                                                        | SHA-256 of archived text                                           |
| -------------------------- | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| Monitorability paper       | 278–288, 2893–2936, 3023–3027, 3095–3106, 3351–3372, 6047–6052, 6284–6331, 6725–6733 | `8ed45818e90a60925eec4b7276c7319579f2e3721603b1138b0d70763a747af1` |
| HCAST, METR PDF            | 207–242, 271–278, 355–366, 387–415, 915–921, 973–1024                                | `bcc711c72413a4b146c0b41f8754f82d60cdd13ff7a33c78752c9105f1ea5e30` |
| Example autonomy protocol  | 114–129, 155–156, 302–308, 333–338, 390–393                                          | `a37c5717e325df7157c05cc27db276a0f0826a24b31d850a97697be54152251c` |
| Post-training enhancements | 21–31, 44–70, 98–110, 118–140                                                        | `632ce84a92563c80f4180d628d56ba3bdddb3f118daeafaa6443a4b76b17cdc2` |
| Elicitation                | 64–102, 263–278                                                                      | `a44bbf625a133e599db609c2f2fb78cbbffd9201ece54f37d06e592ac895b65c` |
| Time Horizon 1.1           | 19–25, 40–44, 64–68, 133–139                                                         | `b94ed3369b286ab3f64cbd5f925aa105c6c3e795373163162913921cd5ee1007` |

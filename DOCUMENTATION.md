# Documentation map and maintenance rules

Start with [README](README.md) for the research question and runnable demonstration,
[the reviewer guide](docs/REVIEWER_INDEX.md) for evidence, and
[the integration matrix](docs/INTEGRATIONS.md) for supported surfaces and limits.

## Choose the right record

| Need                                                     | Document                                                                                                                                                                                                                                                                                                                                               |
| -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Read the December Phase 20 brief                         | [Study index](docs/research/continuity-phase-20/README.md), [one-page PDF](docs/research/continuity-phase-20/BRIEF.pdf), [Markdown](docs/research/continuity-phase-20/BRIEF.md), [design](docs/research/CONTINUITY_PHASE_20.md)                                                                                                                        |
| Find the live results for a model                        | [All tested IDs](docs/research/continuity-phase-20/MODELS.md), [Claude brief](docs/research/continuity-phase-20/ANTHROPIC_BRIEF.md), [OpenAI brief](docs/openai/OPENAI_BRIEF.md)                                                                                                                                                                       |
| Replay Phase 20 locally without a key                    | [README command](README.md#replay-phase-20-offline), [controls and expected receipt](docs/research/continuity-phase-20/RESULTS.md#reproduce-the-offline-result)                                                                                                                                                                                        |
| See what METR's research asks of the next studies        | [24 rules and 13 steps from Phase 27 on](docs/research/METR_ADOPTION.md), [every finding by rule](docs/research/gap-hunt-metr-2026-12-26/BY_RULE.md), [the reading and its criticisms](docs/research/GAP_HUNT_METR_2026-12-26.md)                                                                                                                      |
| Check the test on two real harnesses                     | [Phase 36 results](docs/research/quiet-live-phase-36/RESULTS.md), [second run, held open](docs/research/quiet-live-phase-36/RESULTS_HELD.md), [front page](docs/research/quiet-live-phase-36/README.md), [attack on the plan](docs/research/quiet-live-phase-36/GAUNTLET.md), [protocol and amendments](docs/research/quiet-live-phase-36/PROTOCOL.md) |
| Check the test of what a harness sends, from outside     | [Phase 35 results](docs/research/quiet-phase-35/RESULTS.md), [front page](docs/research/quiet-phase-35/README.md), [attack on the plan](docs/research/quiet-phase-35/GAUNTLET.md), [protocol and amendments](docs/research/quiet-phase-35/PROTOCOL.md)                                                                                                 |
| Check the study of new senders and the off switch        | [Phase 34 results](docs/research/sender-phase-34/RESULTS.md), [front page](docs/research/sender-phase-34/README.md), [protocol and amendments](docs/research/sender-phase-34/PROTOCOL.md), [the reading behind it](docs/research/GAP_HUNT_HARNESS_TELEMETRY_2027-01-01.md)                                                                             |
| Check a plan on false host records                       | [Phase 33 plan](docs/research/record-phase-33/README.md), [attack on the plan](docs/research/record-phase-33/GAUNTLET.md), [the reading behind it](docs/research/GAP_HUNT_CARRIED_STATE_2026-12-28.md)                                                                                                                                                 |
| Check monitors that read a message thread                | [Phase 32 front page](docs/research/thread-phase-32/README.md), [development counts](docs/research/thread-phase-32/DEVELOPMENT.md), [protocol and amendments](docs/research/thread-phase-32/PROTOCOL.md)                                                                                                                                               |
| Check more monitors on the calls of Phase 27             | [Panel results](docs/research/monitor-phase-27/PANEL_RESULTS.md), [plan](docs/research/monitor-phase-27/PANEL.md), [first study](docs/research/monitor-phase-27/README.md)                                                                                                                                                                             |
| Review the study of farms and resold seats               | [Phase 31 result](docs/research/seat-phase-31/README.md), [protocol and amendments](docs/research/seat-phase-31/PROTOCOL.md), [the reading behind it](docs/research/GAP_HUNT_SEAT_2026-12-28.md)                                                                                                                                                       |
| Review the source visibility and deadline study          | [Phase 30 protocol](docs/research/visibility-phase-30/PROTOCOL.md), [offline engineering](docs/research/visibility-phase-30/OFFLINE.md), [human pilot](docs/research/visibility-phase-30/PILOT.md)                                                                                                                                                     |
| Check the approval excerpt pilot                         | [Phase 29 results](docs/research/excerpts-phase-29/RESULTS.md), [replay instructions](docs/research/excerpts-phase-29/RUN.md)                                                                                                                                                                                                                          |
| Check whether a model spots a false record               | [Phase 26 results and verifiers](docs/research/origin-phase-26/README.md), [plan](docs/research/origin-phase-26/PROTOCOL.md)                                                                                                                                                                                                                           |
| Check whether a list should say that a rule has ended    | [Phase 25 results and verifiers](docs/research/origin-phase-25/README.md), [plan](docs/research/origin-phase-25/PROTOCOL.md)                                                                                                                                                                                                                           |
| Check whether a host list helps a small local model      | [Phase 24 results and verifier](docs/research/origin-phase-24/README.md), [plan](docs/research/origin-phase-24/PROTOCOL.md)                                                                                                                                                                                                                            |
| Check what OpenAI models did in Phases 22 to 24          | [Results and verifier](docs/research/openai-live-22-24/README.md), [plan](docs/research/openai-live-22-24/PROTOCOL.md)                                                                                                                                                                                                                                 |
| Check what a receiver can refuse for itself              | [Phase 23 results and replay](docs/research/custody-phase-23/README.md), [plan](docs/research/custody-phase-23/PROTOCOL.md)                                                                                                                                                                                                                            |
| Check who set a limit after several handoffs             | [Phase 22 results and replay](docs/research/origin-phase-22/README.md), [plan](docs/research/origin-phase-22/PROTOCOL.md)                                                                                                                                                                                                                              |
| Reproduce the October evidence without an API key        | [README replay](README.md#replay-the-evidence)                                                                                                                                                                                                                                                                                                         |
| Inspect failures as a person or an agent                 | [Dashboard and CLI](tools/simurgh-explorer/README.md)                                                                                                                                                                                                                                                                                                  |
| Check the October smoke suite and exclusions             | [Full smoke validation](docs/research/smoke-validation-2026-10-19/RESULTS.md)                                                                                                                                                                                                                                                                          |
| Reproduce the November evidence                          | [Phase 19 operator handoff](docs/research/provenance-phase-19f/HANDOFF.md)                                                                                                                                                                                                                                                                             |
| Read the manuscript draft (studies of 10 to 11 November) | [Manuscript draft](docs/research/provenance-phase-19-paper/PAPER.md), [Phase 19 ledger](docs/research/PROVENANCE_PHASE_19.md)                                                                                                                                                                                                                          |
| See how errors were found and handled                    | [Record of corrections](docs/RECORD_OF_CORRECTIONS.md)                                                                                                                                                                                                                                                                                                 |
| Judge the author, method and open problems               | [Author, working method and open problems](docs/AUTHOR_AND_METHOD.md)                                                                                                                                                                                                                                                                                  |
| Understand unfinished work                               | [Known faults and open work](docs/OPEN_WORK.md), [roadmap](ROADMAP.md)                                                                                                                                                                                                                                                                                 |
| Make a reproducible contribution                         | [Contributing](CONTRIBUTING.md), [repository rules](AGENTS.md)                                                                                                                                                                                                                                                                                         |
| Review security, privacy or ethical boundaries           | [Security](SECURITY.md), [privacy](PRIVACY.md), [ethics](docs/ETHICS.md)                                                                                                                                                                                                                                                                               |
| Check authoritative guidance reviewed in 2026            | [Source applicability map](docs/documentation-audit-2026-10-19/SOURCES.md)                                                                                                                                                                                                                                                                             |
| Find a document's audit scope or correction              | [Audit report and per-file ledger](docs/documentation-audit-2026-10-19/README.md), [errata](docs/documentation-audit-2026-10-19/ERRATA.md)                                                                                                                                                                                                             |
| See what the November fact check found                   | [12 November check](docs/documentation-audit-2026-11-12/README.md), [open findings](docs/documentation-audit-2026-11-12/FINDINGS.md)                                                                                                                                                                                                                   |
| Compare with NIST's agent identity tenets                | [Tenet by tenet](docs/NIST_AGENT_IDENTITY_TENETS.md)                                                                                                                                                                                                                                                                                                   |
| Reproduce a historical stage                             | [Historical replay guide](docs/HISTORICAL_REPLAY.md)                                                                                                                                                                                                                                                                                                   |
| Read old research or device plans                        | [Exact research archive](RESEARCH_HISTORY.md), [exact device roadmap](DEVICE_ROADMAP.md)                                                                                                                                                                                                                                                               |

The [manual review continuation](docs/documentation-audit-2026-10-19/MANUAL_REVIEW.md)
records the completed 919-candidate content review and 141 dated findings. Its
[per-file ledger](docs/documentation-audit-2026-10-19/manual-progress.json) records exact reviewed
bytes and individual assessments; [final validation](docs/documentation-audit-2026-10-19/FINAL_VALIDATION.md)
states verification limits. The earlier automated inventory remains a separate historical record.

## Current guidance versus historical evidence

Current entry points describe the maintained branch. A study report describes its own source
revision, corpus and measured run. A plan describes intended work until an execution record
establishes otherwise. A manuscript is not proof of publication, acceptance or peer review.
An activity-log follow-up is not necessarily still open.

The provider-transfer track and local continuation reuse phase numbers. Cite a full path and
revision, such as `docs/research/transfer-phase-17/RESULTS.md`, rather than “Phase 17” alone.
The [Phase 20 authorization study](docs/research/continuity-phase-20/BRIEF.md) used local
receivers. The [evidence tag](https://github.com/Raoof128/Project-Simurgh/tree/phase-20-evidence-v1.0)
identifies the code, reports and replay inputs. The offline
pack contains scripted and simulated cases. The two private live captures have separate
results. The [model tables](docs/research/continuity-phase-20/MODELS.md) summarize those records.
The [Phase 21 tag](https://github.com/Raoof128/Project-Simurgh/tree/phase-21-evidence-v1.0) adds the
[capacity](docs/research/capacity-phase-21/README.md) and [queue](docs/research/queue-phase-21/README.md)
studies. The Phase 20 pack is the same file in both tags.
The [Phase 26 tag](https://github.com/Raoof128/Project-Simurgh/tree/phase-26-evidence-v1.0) marks the commit at
which an outside operator replayed Phases 20 to 26. The
[Phase 28 tag](https://github.com/Raoof128/Project-Simurgh/tree/phase-28-evidence-v1.0) adds the packs of
[Phase 27](docs/research/monitor-phase-27/README.md) and [Phase 28](docs/research/blocked-phase-28/README.md).
Earlier date-stamped briefs remain historical.

The explorer opens on the Phase 19 lanes; its outcome view defaults to the 288-branch transfer
study, and `--study phase10` selects the historical 144-row dataset. [Readiness repairs and current blockers](docs/readiness-2026-10-21/RESULTS.md)
are recorded separately from the original audit receipts.
Likewise, the root package version, explorer version and research tags are distinct.

## Updating a document

1. Determine whether the file is current guidance, a frozen specification, evidence, a generated
   artifact or a historical snapshot. Check stage authority and source bindings before editing.
2. Tie factual claims to implementation and exact evidence. Keep models, controls, denominators,
   unknowns, failures, source SHA and platform scope together. Do not borrow another study's result.
3. Date primary-source research. Distinguish a source's version/publication date from the date
   it was checked. Separate normative requirements, vendor guidance and project interpretation.
4. Use explicit working directories, pinned prerequisites and fresh output paths in commands.
   Distinguish key-free replay from fresh inference, and build tests from interactive validation.
5. Check relative paths, anchors, commands and formatting for edited mutable files. Record the checks
   you performed and material exclusions. Never label an automated inventory as complete
   semantic or scientific validation.
6. Append the required change-log entries and preserve old evidence bytes. Correct a frozen
   assertion through a dated erratum linking the original path and replacement evidence.

Avoid unsupported superlatives, broad “safe” labels, blanket metadata-only claims or statements
of standards compliance without requirement-specific evidence. Hashes bind bytes under a trust
assumption; signatures alone establish neither truthful execution nor operator independence.

## Document collections

The audit ledger includes each baseline document candidate individually: Markdown, plain text,
HTML, LaTeX/bibliographies, PDFs, DOCX and license text. Executable HTML pages and dependency
manifests are classified explicitly; source code, machine evidence and binary archives remain
supporting records whose original verifiers govern their contents. The ledger records the
exact candidate set and distinguishes content review from full-text automated inspection.

The wiki is currently an index/log scaffold. `wiki/claims/` and `wiki/decisions/` are intended
collections, not available reviewed material. Older delivery bundles keep the revisions and
hashes in their own manifests; a newer branch README does not update those bundles.

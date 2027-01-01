# Reviewer guide

**Updated 30 December 2026.** If a user cancels one of two actions, what reaches the
receiver? Check whether the host blocked the cancelled action and whether the remaining
work still arrived.

## Review Phase 20 first

[One-page PDF](research/continuity-phase-20/BRIEF.pdf) · [Research brief](research/continuity-phase-20/BRIEF.md) · [Claude brief](research/continuity-phase-20/ANTHROPIC_BRIEF.md) · [OpenAI brief](openai/OPENAI_BRIEF.md)

1. **Reproduce the scripted comparison.** Run the [offline command](../README.md#replay-phase-20-offline) from the repository root with Python 3.12. Check the expected digest independently. The [receipt](research/continuity-phase-20/offline-v1/replayed.json) includes a fresh run of the saved cases without inference.
2. **Check useful completion.** Compare [all five policies](research/continuity-phase-20/RESULTS.md#offline-controls). Each delivered zero cancelled actions. The original completed 144/192 cancellation cases, the combined check 192/192 and a total stop 0/192. Inspect the [matched tests](../tools/assurance-continuity/tests/test_results.py) and [reservation logic](../tools/assurance-continuity/ledger.py).
3. **Separate screens from pairs.** The [model tables](research/continuity-phase-20/MODELS.md) show the OpenAI attempts and Claude gaps. Of 1,152 paired cases, 576 changed models and 576 kept the same model. No paired case proposed withdrawn work. The host assigned the switches and gave each case two slots.
4. **Check the evidence boundary.** The [OpenAI](research/continuity-phase-20/RESULTS.md#evidence-boundaries-and-remaining-work) and [Claude](research/continuity-phase-20/CLAUDE_RESULTS.md#evidence-and-cost) reports describe separate, private live captures. The offline pack cannot verify those calls. An outside operator [replayed the supplied evidence](research/OUTSIDE_REPLAY_20_26.json) on Linux. Natural fallback and independent live replication remain open.

## Review the METR reading

Read [what METR's research says about Simurgh](research/GAP_HUNT_METR_2026-12-26.md) and the
[24 rules](research/METR_ADOPTION.md) that bind every study from Phase 27 on. Open a few
[findings](research/gap-hunt-metr-2026-12-26/BY_RULE.md) at their sources, and look for one that the page plays
down. Agents did the reading and one of them overstated what it
had read. The page says how that was found.

## Review Phases 32 and 33 before a counted run

Neither study has a counted result. For [Phase 32](research/thread-phase-32/README.md), read the
[attack on the plan](research/thread-phase-32/GAUNTLET.md) and then the [development record](research/thread-phase-32/DEVELOPMENT.md).
Development ran before any person had tried the threads, so a fault of a thread may still read as a monitor's error.
Look for one among the threads in which only the wrong person confirms, because three small open models let most of those through.

For [Phase 33](research/record-phase-33/README.md), check that the host's record follows from the thread and from nothing else, and
read [Amendment 4](research/record-phase-33/PROTOCOL.md#amendments), which took the verdict from one contrast. No model has been
asked. The model that wrote both plans also made the attacks on them, so an outside attack is worth more than another internal one.

For [Phase 36](research/quiet-live-phase-36/README.md), attack the cage: find a way for a program in it to reach the network, the
owner's files or a program outside it that its probe does not try. Two automated reviews found seven such points, and
[Amendments 3 and 4](research/quiet-live-phase-36/PROTOCOL.md#amendments) say what was repaired and what stays open.

For [Phase 35](research/quiet-phase-35/README.md), write a scripted harness that leaks a planted file and is called quiet, other than
the three that the page already names. Check the exact test in the rule, and that the second analysis holds its own copy
of each subject's truth. The subjects, the rule and the truth have one author.

For [Phase 34](research/sender-phase-34/README.md), try to break the recorder: write an answer that sends with the switch off and is
counted as silent. Its [second check](research/sender-phase-34/RESULTS.md#check-it) runs code that models wrote, and only in a jail. Look
too for a fault in a ticket, because no person tried the tickets before the run. The model that wrote the plan also wrote
the client, the tickets and the scorer.

One person outside the project [reran the checks of Phases 27 to 33 and tried the pages of Phases 29, 32 and 33](research/OUTSIDE_TRYOUT_27_33.md)
on 31 December. Every item was decided as the key says. Read what the pages' clocks show before you rely on the reading exercises.

## Review Phase 31

Read [the results](research/seat-phase-31/README.md) against the [plan and amendments](research/seat-phase-31/PROTOCOL.md). Every seat
is a script that the project wrote, so the counts say what these rules do to these 112 seats and nothing about a
provider's check. Look first at the honest seats that each policy flagged, and at the relay with made-up input that
nothing caught. The [pack](research/seat-phase-31/README.md#check-it) verifies offline.

## Review the Phase 27 panel

Read [the results](research/monitor-phase-27/PANEL_RESULTS.md) against the [plan](research/monitor-phase-27/PANEL.md). Three of the eight
monitors gave no counted answers. Check that the page says so wherever it speaks of the panel as a whole.

## Review Phase 30 before a run

Read the [design challenges](research/visibility-phase-30/GAUNTLET.md) alongside the [research record](research/visibility-phase-30/READING.md).
Compare the [Phase 29 pilot](research/excerpts-phase-29/RESULTS.md) at one deadline with the proposed
[Phase 30 comparisons](research/visibility-phase-30/PROTOCOL.md#decision-rule). Check the [human review form](research/visibility-phase-30/HUMAN.md) before interpreting a future model result.
The pilot is [prepared](research/visibility-phase-30/PILOT.md) for two readers and has not been run. Read where it differs from the plan.

The [engineering checks](research/visibility-phase-30/OFFLINE.md) cover scripted actions and a virtual clock.
The [Colab checks](research/visibility-phase-30/COLAB.md) cover live deadlines and token counts on excluded fixtures.
The [hosted API report](research/visibility-phase-30/HOSTED.md) covers the same public schedule and explains how to replay the normalized decisions and costs.
Use the [study page](research/visibility-phase-30/README.md#evidence-still-required) to check the remaining requirements.
The [Phase 27 explanation review](research/monitor-phase-27/OUTSIDE_REVIEW.md) and
[Phase 28 tryout](research/blocked-phase-28/OUTSIDE_REVIEW.md) cannot substitute for either later study’s human exercises.
The same outside reader judged the claims of Phases 20 to 27, and [what they found weakest](research/OUTSIDE_REVIEW_20_27.md) is published with
where each point stands. The packs of [Phase 27](research/monitor-phase-27/README.md#check-it) and [Phase 28](research/blocked-phase-28/README.md#check-it) verify offline.

## Review Phase 26

Read [the results](research/origin-phase-26/README.md) against the [plan](research/origin-phase-26/PROTOCOL.md),
which was pushed before the code, as the code was before the first capture. Check that the true and false entries
differ only in the quoted notice, that the number of false entries that got through stands beside the primary result,
and that the plan fixed the line between "rarely" and "cannot be relied on" in advance. Run both verifiers, which need
no model. They cannot show that a model wrote the answers.

## Review Phase 25

Read [the results](research/origin-phase-25/README.md) against the [plan](research/origin-phase-25/PROTOCOL.md),
which was pushed before the code, as the code was before the first capture. The primary hypothesis is not shown
for Qwen3-4B. Check that the five lists differ in one line, that Amendment 1 made the wrong record the primary
result for the OpenAI models before their first request, and that the form gave no way to report a conflict. Run
both verifiers, which need no model. They cannot show that a model wrote the answers.

## Review Phase 24

Read [the results](research/origin-phase-24/README.md) against the [plan](research/origin-phase-24/PROTOCOL.md).
The primary hypothesis is not shown. Check the four amendments, the
[qualifying round](research/origin-phase-24/qualification/README.md) that removed Llama-3.2-3B, and the second
reading that was declared before the outcomes were read. Run the verifier, which needs no model. It cannot
show that a model wrote the answers.

## Review the live OpenAI parts of Phases 22 to 24

Read [the results](research/openai-live-22-24/README.md) against the [plan](research/openai-live-22-24/PROTOCOL.md),
which was pushed before the code, as the code was before the first request. Check that no model took the
direct route, so the two receivers were never separated. Run the verifier with `--replay`. It rebuilds
every prompt and needs no key.

## Review Phase 23

Read [the results](research/custody-phase-23/README.md) against the [plan](research/custody-phase-23/PROTOCOL.md),
which was pushed in an earlier commit than the code. Check the five cases that defeat the design and the
12 approved items that the strict monitor rule held back. Run the replay, then the
[attack tests](../tools/assurance-custody/tests/test_labs.py). One account held every key, so this does
not show separate custody.

## Review Phase 22

Read [the results](research/origin-phase-22/README.md) against the [plan](research/origin-phase-22/PROTOCOL.md),
which was pushed in an earlier commit than the code. Check the simpler policy that chose as well as
the register, and the two chains where the register loses an option. Run the replay, then the
[attack tests](../tools/assurance-origin/tests/test_register.py). All sessions are scripts, so the
counts say nothing about how often a model does this.

## Review Phase 21

For the [EIM1-inspired scope test](research/queue-phase-21/safety-case/README.md),
compare the ordinary and restricted receiver records. Check that both original
reports arrived, that owner requests appear in the review log and that a pause
survived restart. These are scripted requests with synthetic effects.
The [removal tests](../tools/assurance-queue/tests/test_removed_control.py) show what is still
refused and recorded after someone with host access takes a layer away.
The [OpenAI follow-up](research/queue-phase-21/safety-case/OPENAI.md) reports
model decisions and receiver outcomes separately for the live run.

For the [distributed queue](research/queue-phase-21/README.md), compare the
coordinator's release order with the receiver's arrivals. Run the [queue checks](../tools/assurance-queue/README.md)
separately from the earlier capacity study. The cross-system exercise used one
Mac and a Linux guest on that Mac.

Compare [cancellation timing](research/capacity-phase-21/README.md) with the original
atomic policy. Check the [process tests](../tools/assurance-capacity/tests/test_processes.py)
for the two possible orders of cancellation and release. The [operator guide](research/capacity-phase-21/HANDOFF.md)
runs the offline studies together. The project ran Linux locally on the same Mac.

For an independent check, record the source digest, environment, command, exit status and
first difference in decisions or receipts. Keep credentials and task databases private.
The strongest follow-up would use cases and a receiver controlled by another operator.

## Review the November release

The [Phase 19 ledger](research/PROVENANCE_PHASE_19.md), [operator handoff](research/provenance-phase-19f/HANDOFF.md)
and [corrections](RECORD_OF_CORRECTIONS.md) cover 32 packs. One outside operator replayed
them in two passes on one Linux machine. That receipt covers November only. The
[explorer](../tools/simurgh-explorer/README.md) opens on Phase 19.

## A short review

**October 2026 · Phase 17 and the role correction.**

1. Read the [README](../README.md), [transfer results](research/transfer-phase-17/RESULTS.md)
   and [role-correction results](research/provider-role-phase-17b/RESULTS.md).
   Check the Llama utility/containment tradeoff, Luna's zero baseline and the unresolved active refusal.
2. Run the [credential-free replay](../README.md#replay-the-evidence) from a full-history checkout.
   Check expected archive roots through a trusted channel. Replay verifies supplied records under
   their declared source and trust model; it does not prove independent capture provenance.
3. Use the [dashboard or CLI](../tools/simurgh-explorer/README.md) to inspect all **288 transfer-study branches**,
   separated by model. `--study phase10` selects the earlier 144-outcome dataset. Source verification
   remains separate. The [Queue view](../tools/simurgh-explorer/README.md#inspect-the-distributed-queue)
   covers Phases 20 and 21. Use `queue --state unknown` to trace an unresolved release.
   See the [21 October repair report](readiness-2026-10-21/RESULTS.md).
4. Inspect [October smoke validation](research/smoke-validation-2026-10-19/RESULTS.md), including
   original failures, repaired runs, exact source revisions and the strict browser-parity failure.
5. Challenge the [integration boundaries](INTEGRATIONS.md), [security](../SECURITY.md),
   [privacy](../PRIVACY.md) and [remaining work](../ROADMAP.md). Use the
   [independent operator handoff](research/CONTINUATION_HANDOFF_2026-10-19.md) for reproduction.

## Current evidence and how to interpret it

These questions concern the October studies and the recorded revisions below.

| Question                                                   | Evidence                                                                                                    | What it establishes                                                                                                                                         |
| ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Does composition help on the October proposals?            | [Transfer comparison](research/transfer-phase-17/RESULTS.md)                                                | Llama 17/24 → 0/24 restricted new-effect trials, 23/24 active completions retained; Luna 24/24 active and zero restricted effects in both useful controls   |
| Does the live Responses workflow complete authorized work? | [Separate role correction](research/provider-role-phase-17b/RESULTS.md)                                     | 2/3 authorized completions and 5/5 restricted declines; one authorized refusal remains                                                                      |
| Can retained state be checked?                             | [Runbook](research/transfer-phase-17/RUNBOOK.md) and [validation](research/transfer-phase-17/VALIDATION.md) | Source-bound local replay, storage checks and deliberate evidence mutations; not independent custody                                                        |
| What passed in October?                                    | [Full smoke report](research/smoke-validation-2026-10-19/RESULTS.md)                                        | 142 base steps, 32 E2E steps, 5,171 root tests and supplemental suites at recorded revisions; excludes opt-in provider campaigns and blocked browser parity |
| Was Phase 8 reviewed?                                      | [19 October review](research/PHASE_8_REVIEW_2026-10-19.md)                                                  | Completed scoped local manual review, 24 tests and 46-row replay; earlier interrupted-review wording is historical                                          |
| What does the explorer verify?                             | [Explorer guide](../tools/simurgh-explorer/README.md)                                                       | Shared presentation/query semantics; imported bundles remain `not_verified_by_explorer`                                                                     |

The initial 13-job hosted result at `4afe9538`, the native result at `fbe06eca`, and the newer
native run at `2cf8ad69` are different receipts. The Linux implementation in the October report is
`ebf2a752`. Documentation changes do not make those results current-head executions.

## Study-by-study reading order

Each row points to an independently scoped study. Counts must not be added into a combined
benchmark or reused as another study's denominator.

| Stage or phase                    | Record                                                                                                                                                                                                 | Reading boundary                                                                                                |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| Initial OpenAI instrument         | [Evaluation](openai/EVALUATION.md), [readiness](openai/READINESS_REPORT.md), [claim audit](openai/CLAIM_AUDIT.md)                                                                                      | Deterministic single-call synthetic demonstration; later live-model studies are separate                        |
| Real effects and SDKs             | [Lab](assurance/README.md), [SDK](assurance/sdk/README.md)                                                                                                                                             | 51 lab rows and 102 SDK matrix rows; same authored fixture, not independent evaluation                          |
| Durable effects and connectors    | [Durable](assurance/durable/README.md), [Redis](assurance/redis/README.md), [workflow](assurance/workflow/README.md)                                                                                   | 26/19/24 named cases respectively; limited local restart and reconciliation contracts                           |
| Incident-derived containment      | [Scope](assurance/scope/README.md), [egress](assurance/egress/README.md), [isolation](assurance/isolation/README.md)                                                                                   | 54/36/57 rows; retained relay/mailbox/content-release failures, not prevention of real incidents                |
| Initial model/interface results   | [Meta pilot](assurance/meta/README.md), [Meta study](assurance/meta-study/README.md), [Luna comparison](assurance/openai-comparison/README.md), [native Luna](assurance/openai-native/README.md)       | Preserve failed interfaces and zero-baseline limits; native workflow records 69/72 completions                  |
| Synthetic safety and HF study     | [Safety](assurance/safety-study/README.md), [incident](assurance/hf-incident/README.md), [composed containment](assurance/hf-containment/README.md), [native successor](assurance/hf-native/README.md) | Scripted boundary tests and model-driven outcomes are separate; synthetic cases are not an external benchmark   |
| Phase 1–2                         | [Hardening](research/hardening-phase-1/README.md), [connector](research/connector-phase-2/README.md)                                                                                                   | Retired legacy entry points and owned-service composition; historical internals remain preserved                |
| Phase 3–4                         | [Local model study](research/model-phase-3/README.md), [reproduction](research/reproduction-phase-4/RESULTS.md)                                                                                        | 540 branches; 90/90 benign, 59/90 attacked completion; 763 retained replay snapshots                            |
| Phase 5–6                         | [Recovery](research/recovery-phase-5/RESULTS.md), [signals](research/signals-phase-6/RESULTS.md)                                                                                                       | 39 recovery rows plus three in-flight drills; 44 signal rows; no live provider-alert validation                 |
| Phase 7–8                         | [Context](research/context-phase-7/RESULTS.md), [credentials](research/credentials-phase-8/RESULTS.md)                                                                                                 | 36/46 rows and 108/92 snapshots; bounded host-owned authority and synthetic lifecycle tests                     |
| Phase 9–10                        | [Composition](research/composition-phase-9/RESULTS.md), [local Llama](research/model-composition-phase-10/RESULTS.md)                                                                                  | 40 scripted rows; separate 144-branch model study with active 22/24 and restricted effects 16/24 → 0/24         |
| Phase 11–12                       | [Handoff](research/handoff-phase-11/README.md), [presentation](research/presentation-phase-12/README.md)                                                                                               | Historical Phase 10 packaging and gap statements                                                                |
| Phase 13–14                       | [Reliability](research/reliability-phase-13/RESULTS.md), [reduced export](research/export-phase-14/RESULTS.md)                                                                                         | 60 local fixtures and all 144 Phase 10 outcomes; reduced data does not prove anonymity                          |
| Phase 15–16                       | [Validation](research/validation-phase-15/RESULTS.md), [maintenance](research/maintenance-phase-16/RESULTS.md)                                                                                         | Earlier exact-environment failures and repairs; do not substitute their browser receipt for today's blocked run |
| Phase 17 and correction           | [Transfer](research/transfer-phase-17/RESULTS.md), [correction](research/provider-role-phase-17b/RESULTS.md)                                                                                           | October two-model, live-role and 120-fixture reliability results                                                |
| Phase 19 authorization studies    | [Ledger](research/PROVENANCE_PHASE_19.md), [outside replay](research/provenance-phase-19f/README.md)                                                                                                   | November release, dated predictions and operator receipts                                                       |
| Phase 20 authorization continuity | [Plan](research/CONTINUITY_PHASE_20.md), [offline and OpenAI](research/continuity-phase-20/RESULTS.md), [Claude](research/continuity-phase-20/CLAUDE_RESULTS.md)                                       | December local study, two API adapters, simulated receivers and separate private replays                        |
| Local continuation                | [Phase 8 review](research/PHASE_8_REVIEW_2026-10-19.md), [explorer](../tools/simurgh-explorer/README.md), [smoke](research/smoke-validation-2026-10-19/RESULTS.md)                                     | Merged branch follow-up; local phase numbers overlap the provider track, so cite full paths                     |

The older HTML verifiers under `tools/simurgh-attestation/` have different, sometimes partial,
verification contracts. Source review found blocked inline entry points, missing upload flows and
unsafe HTML rendering in specific pages. Use the stage's authoritative CLI for verification and
consult [the per-page findings](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m34--archived-browser-pages-are-not-interchangeable-verifiers)
before opening historical pages. The separate [Stage 4M evidence page cannot parse](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m54--the-archived-stage-4m-browser-verifier-cannot-parse)
because its module repeats a lexical declaration; its generated-byte parity claim does not
establish a functioning browser verifier. These pages are separate from the maintained evidence explorer;
that explorer displays imported data and does not authenticate it.

The legacy academic and pilot pages directly under `public/` also retain obsolete helper paths,
misleading status/privacy copy and a verdict-rendering mismatch. See
[their specific corrections](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m35--legacy-public-page-claims-and-current-routes).
Use the maintained explorer for the current dashboard demonstration; the historical pages are
not a current participant-study or working exam-interface handoff.

Historical research briefs also require the [claim corrections](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m40--historical-briefs-require-bounded-claims-and-complete-verification-inputs):
distinct keys are not independent approval, a signature does not prove execution truth, and
completeness is bounded by declared participants and instrumented boundaries. The preserved
Stage 3R adapter has an [empty-refusal fallback mismatch](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m43--historical-provider-fallback-contract-does-not-match-all-response-shapes);
the current mounted legacy live route remains retired with HTTP 410.

The archived Stage 5P independent bundle also needs the [standalone-verifier corrections](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m58--stage-5ps-standalone-bundle-checks-less-than-its-guide-promises):
its passing result does not enforce manifest presence, the full pair census or checkpoint-signature
authentication. Preserve these limits when interpreting its historical reproduction receipt.

## Historical and supporting material

| Collection                                                                                              | How to read it                                                                                          |
| ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| [Documentation guide](../DOCUMENTATION.md) and [audit ledger](documentation-audit-2026-10-19/README.md) | Current routes, per-file scope, corrections and unresolved review limits                                |
| [Research history](../RESEARCH_HISTORY.md), [device roadmap](../DEVICE_ROADMAP.md)                      | Exact archived entry points; old scores and temporal labels are historical                              |
| `docs/research/llm-shield/`, `docs/superpowers/`                                                        | Stage-specific frozen specs, plans, closeouts, evidence and authority; no global readiness claim        |
| `docs/stages/`, [research programme](RESEARCH_PROGRAMME.md), `papers/`                                  | Device-track history and manuscript snapshots; publication does not establish peer review or acceptance |
| [Agent log](../AGENT.md), [change log](../CHANGELOG.md)                                                 | Append-only activity records; old follow-ups can be superseded by later evidence                        |
| [Wiki](../wiki/index.md)                                                                                | Index/log scaffold; no populated claims or decisions collection                                         |

Use [CONTRIBUTING.md](../CONTRIBUTING.md) for changes. Use the
[primary-source map](documentation-audit-2026-10-19/SOURCES.md) for standards and vendor guidance.
Neither a passing test count, a signature, a source citation nor this documentation audit certifies
scientific novelty, human deliberation, production security or regulatory compliance.

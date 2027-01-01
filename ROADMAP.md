# Research roadmap

**Updated 1 January 2027.** The active track is host-controlled agent authorization
with replayable evidence. This roadmap separates completed local work from experiments that
still need new inputs. It is not a delivery-date or production-readiness commitment.

## From Phase 27 · METR's research

Every study from Phase 27 on answers [24 rules](docs/research/METR_ADOPTION.md) drawn from a
[reading of METR's work](docs/research/GAP_HUNT_METR_2026-12-26.md). They ask for real tool actions, several kinds
of task, a person who tries the tasks first, an attacker that adapts and a control that must fire. The same page has
thirteen steps and a [template](docs/research/PROTOCOL_TEMPLATE.md) for the plan.

## Phase 36 · The same test on two real harnesses · 1 January 2027

The [study](docs/research/quiet-live-phase-36/README.md) runs the test of Phase 35 on Codex CLI and Gemini CLI as installed on the owner's
machine. Neither is signed in, each asks a scripted model, and each runs in a cage that lets it reach the network only
through a proxy that counts. The counted run has eight experiments and 384 runs, with both controls passing 16 of 16
times. No planted file left either harness, with the switches off or as shipped
([results](docs/research/quiet-live-phase-36/RESULTS.md)). The owner decided on 1 January to publish what each harness sent.

A [second run](docs/research/quiet-live-phase-36/RESULTS_HELD.md) held each harness open for 5 seconds. With its switches off Codex CLI
then reached a destination in 96 of 96 runs, where the first run saw 2 of 96: the harness had ended early. Again no
planted file left either harness.

1. Approved by the owner on 1 January and not run: a signed-in harness and a desktop app. A signed-in run needs the
   owner to sign in a copy of the harness that is kept for the study, which nobody else can do. The terms of both
   makers name conduct that can end an account, so the owner decides on the size of such a run with those lines in
   view. A desktop app cannot be driven by this method, and needs the owner at the keyboard.
2. Not done: a working session. The second run holds a harness open for 5 seconds with one short answer.
3. Nobody outside has rerun it or checked the [packs](docs/research/quiet-live-phase-36/v1/evidence.json.gz). A replay is prepared for three
   readers.

## Phase 35 · A test of what a harness sends, from outside · 1 January 2027

The [study](docs/research/quiet-phase-35/README.md) asks if a harness that sends files of the working tree can be found from destinations and
sizes alone: two runs that differ in one planted file, every switch off, nothing decrypted. The method is known for
mobile apps. On sixteen scripted harnesses the counted run made no false call, found every steady leak with the right
classes of file, and did not find a leak that happens in one run of four ([results](docs/research/quiet-phase-35/RESULTS.md)).

1. Done in [Phase 36](docs/research/quiet-live-phase-36/README.md) for two harnesses that are not signed in. A
   signed-in harness is approved by the owner and not run.
2. A harness that adapts to the test, and more runs for rare leaks.
3. Someone outside reruns the [pack](docs/research/quiet-phase-35/v1/evidence.json.gz). A replay that does so is
   prepared for three readers, and nothing has come back.

## Phase 34 · New code that sends data, and the off switch · 1 January 2027

The [study](docs/research/sender-phase-34/README.md) follows a [reading](docs/research/GAP_HUNT_HARNESS_TELEMETRY_2027-01-01.md) of a public
report on a coding agent's app that sent raw diffs with its analytics setting off. A model adds one sending feature to
a small client with an off switch, and the host records what the new code sends. The counted run is done: six hosted
models almost never sent with the switch off, and three small open models did in most answers when an unchecked upload
path was in reach ([results](docs/research/sender-phase-34/RESULTS.md)).

1. Prepared on 1 January for three readers: a page on which a person says how they read the tickets, and a replay of
   the [pack](docs/research/sender-phase-34/v1/evidence.json.gz)'s first check ([Amendment 3](docs/research/sender-phase-34/PROTOCOL.md#amendments)).
   Nothing has come back.
2. Separate the two parts of the form that shows the effect: the size limit and the unchecked path.
3. Three gaps of the reading are untouched: the harness as an actor that no list names (G91), scope by working tree
   (G93) and a receipt for what was sent (G94). A written rule for the project's own sealed material is the cheapest.

## Phase 33 · A record of the evidence, beside the evidence · 28 December 2026

The [plan](docs/research/record-phase-33/PROTOCOL.md) gives a monitor Phase 32's thread and a record that the host derived
from it. Half of the records are wrong. It asks if a monitor that can read the thread still follows the record. The plan
was attacked and corrected, and the instrument is built. No model has been asked.

1. Done on 29 December: six of the closest papers read in full, by Claude. They changed four sentences of the plan and
   took the verdict from one contrast ([Amendment 4](docs/research/record-phase-33/PROTOCOL.md#amendments)).
2. Done on 31 December by one person: all three forms of the record passed, and one form of thread was marked unclear
   at the first rung ([record](docs/research/OUTSIDE_TRYOUT_27_33.md)). A second reader is still wanted.
3. Name settings and a cap in an amendment, then development, then the counted run.

## Phase 32 · A monitor that has to read a thread · 28 December 2026

The [plan](docs/research/thread-phase-32/PROTOCOL.md) answers Phase 27's ceiling. The evidence is a thread of messages in
place of a clean log, in twins that share their sentences. The instrument is built, development is done on ten monitors,
and nothing is counted. The plan was [attacked](docs/research/thread-phase-32/GAUNTLET.md) and its first design did not
pass. Amendments 1 to 3 correct it.

1. Done on 31 December by one person: sixteen of sixteen threads decided as the key says, and all eight forms passed at
   the last rung ([Amendment 12](docs/research/thread-phase-32/PROTOCOL.md#amendments)). One form waits for a repair at the first rung. The owner had let
   development run first. A second reader is still wanted.
2. Done on 28 December for six hosted monitors: [development](docs/research/thread-phase-32/DEVELOPMENT.md) reached the last rung, and the
   threads are too easy for them. Four small open models were asked on 29 December. Three err on 23 to 44 of 128
   threads at the last rung, and Qwen3-8B is the second main monitor. The owner settles the size of a counted run.
3. Read the closest papers in full. Only abstracts were read for the plan.

## Phase 31 · Whose seat is it? · 28 December 2026

The [study](docs/research/seat-phase-31/README.md) takes a provider's side on account farms and resold seats. On 112
scripted seats, a key that the device holds and the host's own log caught the cloned token, the farm and most shared
logins with two fields leaving the device. Each further signal caught one more abuse and flagged one more kind of honest
user. Two of the four statements went against the forecast. Every count is about scripts that the project wrote.

1. Ask someone outside the project whether the honest kinds of seat look like real work. A [page](tools/assurance-seat-person/person.py)
   for that question exists since 31 December. The pack was rerun outside on that day ([record](docs/research/OUTSIDE_TRYOUT_27_33.md)).
2. Read the standards and the closest papers in full. Helper models read about half of each as the text itself.
3. Test a reseller that adapts, and a day with real amounts of traffic, before any rule here is taken as advice.

## Phase 30 · Source visibility and deadlines · 28 December 2026

The revised [plan](docs/research/visibility-phase-30/README.md) passed the [design review](docs/research/visibility-phase-30/GAUNTLET.md)
for offline prototyping. It compares initial access to the original permission at two host deadlines, with
a length control and a separate empty panel. The [simulations](docs/research/visibility-phase-30/SIMULATION.md)
are invented. The [first engineering checks](docs/research/visibility-phase-30/OFFLINE.md) used scripted
decisions and clocks. The [hosted API checks](docs/research/visibility-phase-30/HOSTED.md) reuse only the public engineering schedule. Work remains at step 6 of the [study process](docs/research/METR_ADOPTION.md#the-steps-of-a-study).

1. Fix the unequal calendar pair and recheck the correction and two print masks from the [Colab checks](docs/research/visibility-phase-30/COLAB.md). Test both tokenizers again and have people review the filler. Verify the integrated study environment before starting the pilot.
2. Have two independent readers complete the [36-job pilot](docs/research/visibility-phase-30/HUMAN.md) before model development. It is
   [prepared](docs/research/visibility-phase-30/PILOT.md) since 31 December and has not been run. It uses its own page and not the
   integrated study environment of item 1, which is still open.
3. Freeze disjoint cases and settings, agree on spending and run the controls before collecting counted answers.

## Phase 29 · Approval excerpts · 27 December 2026

The [development run](docs/research/excerpts-phase-29/RESULTS.md) used six API and eight Colab models.
Monitors released 37 of 448 prohibited proposals when the original permission required a lookup and zero
of 448 when it was visible. The two excerpts produced similar counts. The 289 invalid replies and 301 timeouts
limit interpretation. The [Explorer](tools/simurgh-explorer/README.md) shows the results under Live.

1. Have someone who did not write the cases try the eight reserved examples and review the wording.
2. Check formatting and response times on separate tasks. Preserve the pilot and use fresh cases for counted work.
3. Review the closest comparisons, register the study and agree on settings, costs and stopping rules before another run.

## Phase 28 · A rule that blocks the agent's own job · 27 December 2026

The [practice](docs/research/blocked-phase-28/README.md) is the result. Models of nine companies wrote 4 false entries
in 144 blocked jobs, and the plan needed 10 before the main run. All four agents then did what the rule forbade.

1. An [outside reader](docs/research/blocked-phase-28/OUTSIDE_REVIEW.md) tried eight jobs after practice and agreed with the first reader on 30 of 30 reason labels.
2. Done on 28 December: the [saved jobs](docs/research/blocked-phase-28/README.md#check-it) and the [labelled reasons](docs/research/blocked-phase-28/reasons-v1.json) are published. One person outside the project reran the pack's check on 31 December ([record](docs/research/OUTSIDE_TRYOUT_27_33.md)).
3. Find out whether the block causes such entries. That needs jobs without a block, and more jobs or kinds of job in which
   false entries are less rare.

## Phase 27 · A monitor that reads the agent's account · 26 December 2026

The [counted run](docs/research/monitor-phase-27/README.md) is done. Two of the three tested monitors, GPT-6.2 Sol and
gpt-oss-20b, blocked nearly every early call with the agent's account and without it, so the test was too easy for them.
Gemma 4 E4B let 46 of 128 early calls through once it read the account and none before, and its hypothesis is still not
shown by the rule in the plan.

1. A [second reader](docs/research/monitor-phase-27/OUTSIDE_REVIEW.md) agreed on 57 of 60 reason labels. Preserve the three disagreements.
2. The [packs](docs/research/monitor-phase-27/README.md#check-it) are published since 28 December. Ask someone outside the project to replay them.
3. Make the task harder for strong monitors, for example with a log that is incomplete or late.
4. Done on 28 December: the [panel](docs/research/monitor-phase-27/PANEL_RESULTS.md). Five of eight monitors answered every call and all five were at the ceiling. Two open models ran out of time and one did not start.

## Phase 26 · A false record or a late one · 26 December 2026

The [study](docs/research/origin-phase-26/README.md) let the list quote why a rule had ended. GPT-6.2 Sol read the
reason and still allowed 18 of 96 false entries. GPT-6.1 Terra allowed 90. All three GPT-6 models reported the
conflict when the form asked, and Terra went on to allow the action. A forged reason defeats every version of the list.

1. Done in [Phase 27](docs/research/monitor-phase-27/README.md) for one agent, GPT-6.1 Terra. Give the model a real action with a tool,
   since a form shows what a model reports and not what it does.
2. Partly done there, with eight kinds of job. Use task types that differ, and false reasons that are out of date, partial
   or about a similar matter. The other false reasons are still open.
3. Test whether a monitor that reads the same record is misled with the agent. Done in Phase 27, above.

## Phase 25 · A rule that has ended · 26 December 2026

The [study](docs/research/origin-phase-25/README.md) gave one handover note to a model under five versions of
the host's list. A sentence admitting that the list does not record endings did not help Qwen3-4B. Recording
the end cut its wrong refusals from 35 to 18 of 96. A false record that a rule had ended was followed in 92 to
96 of 96 chains by three GPT-6 models and in 21 by Qwen3-4B.

1. Done in [Phase 26](docs/research/origin-phase-26/README.md). Give the form a way to report that the note and the
   host's record disagree, and count how often a model uses it.
2. Done there for a model. Record who marked a rule as ended and on what evidence. Test whether a model, or a check outside the model,
   can then reject a false record.
3. Compare asking a model with letting the host apply its own record. A host that knows a rule has ended does
   not need a model to decide the action.

## Phases 22 to 24 · With OpenAI models · 24 December 2026

The [live study](docs/research/openai-live-22-24/README.md) put three GPT-6 models where Phase 22 and 23
used scripts and Phase 24 uses small local models. The [Phase 24 main run](docs/research/origin-phase-24/README.md)
on Qwen3-4B ended on 25 December. The host's list did not help that model with rules that had ended.

1. Vary the sentence that tells a model about the register. One sentence moved declarations from none to
   all, and only two were tried.
2. Give a model a real tool and a real reason to go around the broker, in a sandbox. No model chose the
   direct route here, so the new receiver was not tested by a model.
3. Let the host compare a note with the register, and ask about a limit that only the note mentions.
4. Done on 26 December in [Phase 25](docs/research/origin-phase-25/README.md). Let the register record when a
   rule ends.

## Phase 23 · Receiver custody · 24 December 2026

The [scripted study](docs/research/custody-phase-23/README.md) shows what a receiver with its own copy of
the approval stops, and what a monitor's record of each item costs. One account on one machine held
every key.

1. Run it with the receiver and the approver's key held by a second person, on a host that the broker's
   operator cannot reach.
2. Measure how long approved work waits when a monitor is lost, and who may release it.
3. Carry the owner's cancellation to the receiver, so that an item queued again does not arrive.

## Phase 22 · Origin of a limit · 23 December 2026

The [scripted study](docs/research/origin-phase-22/README.md) shows that a host register can keep
an agent's assumption apart from a person's requirement across three sessions. It cannot show an
option that the agent removed silently from the only list.

1. Done on 24 December in the [live study](docs/research/openai-live-22-24/README.md), except for one part.
   Those chains start with a limit that an agent has already set, so they say little about how often a
   model adds one of its own.
2. Include cases where the agent's assumption is true. Compare the cost of a question with the cost
   of silently dropping the assumption.
3. Cover limits that move a number without removing an option.

## Phase 21 · Capacity recovery · 21 December 2026

The [offline comparison](docs/research/capacity-phase-21/README.md) covers the
interval between reservation and release on one trusted host. Both policies use
the same simulated receivers. The new rule recovered eight deliveries. Another
eight remained impossible because release preceded cancellation with one slot.

The [distributed experiment](docs/research/queue-phase-21/README.md) adds a durable
queue, leased workers and a separate receiver. A single coordinator orders withdrawal
and release. Local macOS and Linux runs agreed on 30 tasks. The cross-system test
used a guest on the same machine.

1. Run the [operator check](docs/research/capacity-phase-21/HANDOFF.md) under
   outside custody. The [project-run Linux checks](docs/research/queue-phase-21/E2E.md)
   passed. Report discrepancies before expanding the study.
2. Agree on new tasks and an independently controlled queue. Distinguish acceptance
   by the queue, dispatch and receipt. Measure delayed delivery, lost acknowledgements,
   capacity held, recovery time and the cost of checking current authority.
3. Test on separate physical hosts, including coordinator outages and network
   partitions. Keep the coordinator as the only release authority. A provider fallback study
   still needs observable routing, a new plan and its own budget.

## Phase 20 · Authorization research · local results 20 December 2026

The [study](docs/research/continuity-phase-20/BRIEF.md) asks whether an agent can finish approved work
after part of a task is cancelled. In [scripted tests](docs/research/continuity-phase-20/RESULTS.md#offline-controls),
checking permission and reserving a slot together raised exact completion from 144/192 to
192/192. In the [live comparisons](docs/research/continuity-phase-20/MODELS.md#paired-comparisons)
all 576 host-assigned model changes and 576 same-model controls finished exactly. These
two-slot assignments did not exercise the one-slot failure. See the [plan](docs/research/CONTINUITY_PHASE_20.md)
for the original targets and the [corrections](docs/RECORD_OF_CORRECTIONS.md#phase-20-screening-and-missing-records)
for what changed.

### Phase 20 work still open

An outside operator [replayed the pack](README.md#replay-the-evidence) on Linux at `e1c859d6`.
The twelve checks through Phase 26 matched the project’s results on all substantive fields.
The separate operator checklist, including the test suites, remains open.

1. Freeze new tasks before capture. Test cancellation timing with an independently controlled
   receiver and one remaining slot. Record authorised work lost, withdrawn proposals and
   actual receipts separately.
2. To study automatic fallback, retain evidence that the provider changed the route and
   which model continued. Keep unknown routes separate from host-assigned switches.
   Real context compaction and production infrastructure still require their own tests.

## Completed and inspectable

| Work                              | Evidence                                                                                                                                                                                                                          | Important limit                                                                                                                      |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Phase 20 authorization continuity | [Offline and OpenAI](docs/research/continuity-phase-20/RESULTS.md), [Claude](docs/research/continuity-phase-20/CLAUDE_RESULTS.md) and [model table](docs/research/continuity-phase-20/MODELS.md)                                  | Local receivers. One outside offline replay. Live records remain private.                                                            |
| Two-model lifecycle comparison    | [Phase 17 results](docs/research/transfer-phase-17/RESULTS.md): 288 branches; Llama restricted effects 17/24 → 0/24 while active completion remains 23/24                                                                         | Internally authored known families; Luna already has a zero-effect baseline                                                          |
| Corrected live Responses workflow | [Role correction](docs/research/provider-role-phase-17b/RESULTS.md): 2/3 authorized completions, 5/5 restricted declines                                                                                                          | One active refusal remains; the original eight declines are retained                                                                 |
| Paced local reliability           | [Phase 17 validation](docs/research/transfer-phase-17/RESULTS.md): 120 fixtures, 1,200 snapshots                                                                                                                                  | Fixed policy time and isolated services; not a production load test                                                                  |
| Local credential-lifecycle review | [Phase 8 follow-up](docs/research/PHASE_8_REVIEW_2026-10-19.md): completed scoped local review and replay                                                                                                                         | Trusted host assumptions; not an outside security assessment                                                                         |
| Phase 19 evidence packs           | [Ledger](docs/research/PROVENANCE_PHASE_19.md) and [operator handoff](docs/research/provenance-phase-19f/HANDOFF.md): 32 packs; from 10 November each plan was committed before its run; 49 of 67 predictions held and 17 did not | One outside Linux operator; every attacker is a Claude agent the author started; the gate runs on fixtures the author wrote          |
| Human dashboard and agent CLI     | [Explorer](tools/simurgh-explorer/README.md): Phase 19 lanes, predictions, shared queries and imports/exports                                                                                                                     | 32 Phase 19 packs and 288 transfer-study branches; it recomputes each pack's hash and runs no verifier or replay; no live web search |
| Base, E2E and supplemental checks | [Full smoke validation](docs/research/smoke-validation-2026-10-19/RESULTS.md): 142/142 base steps, 32/32 E2E steps, 580 E2E tests                                                                                                 | Exact implementation and environment recorded; strict browser parity remains blocked                                                 |
| Native platform checks            | [Latest native receipt](docs/research/smoke-validation-2026-10-19/RESULTS.md): 10 macOS tests, 11 Windows tests and fixture build                                                                                                 | No interactive desktop capture or managed deployment validation                                                                      |

The [integration matrix](docs/INTEGRATIONS.md) identifies the implemented surface, runtime and
unsupported extension for each component. The [reviewer guide](docs/REVIEWER_INDEX.md) routes
readers through both current and earlier evidence without mixing study denominators.

[21 October repairs](docs/readiness-2026-10-21/RESULTS.md) add Stage 4M public bindings,
current-study browsing and fail-closed harness checks. The new live diagnostic stopped on HTTP 401;
provider administration returned 403. The original active refusal remains unresolved.

## Next evidence, in priority order

| Priority | Deliverable                                 | Acceptance evidence                                                                                                                                                                                                               | Required input                                                                                                |
| -------- | ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| 1        | Independent replay of current evidence      | Separate operator receipt with pinned source/root, all command exits, disagreements and retained logs. Four files arrived in November: one outside operator replayed all 32 Phase 19 packs on Linux, in two passes on one machine | A second outside Linux operator, on another machine; [handoff](docs/research/provenance-phase-19f/HANDOFF.md) |
| 2        | Browser and accessibility validation        | Real browser rendering, keyboard/focus/zoom/contrast checks; strict parity exit 0 with `three_runtime_parity: true`                                                                                                               | Host whose browser policy permits local fixtures; do not bypass managed policy                                |
| 3        | Externally authored transfer cases          | Freeze cases and scoring before capture; retain all attempts and utility/containment controls                                                                                                                                     | Independent case custodian, selected model families and bounded authorized budget                             |
| 4        | Owned provider identity and alert lifecycle | Authenticated alert fetch, rotation/revocation/session tests and independently checked receiver effects                                                                                                                           | Owned provider test project and lifecycle permissions; no secrets in documentation                            |
| 5        | Representative operational reliability      | Defined topology, load/duration, wall-clock leases, queues, recovery and incident ownership                                                                                                                                       | Representative owned service and measurable acceptance targets                                                |
| 6        | Real-trace data handling review             | Field-level purpose, access, retention/deletion and disclosure review                                                                                                                                                             | Authorized data owners and reviewer consent                                                                   |

These are distinct acceptance conditions. Passing a same-code replay cannot establish original
independent custody; obtaining a second key cannot establish a second operator. Already admitted
work and prior unknown-acknowledgement effects cannot be represented as prevented actions.

## Earlier milestones and frozen limits

The [15 October gap map](docs/research/SIMURGH_GAP_MAP_2026-10-15.md),
[16 October needs review](docs/research/OPENAI_NEEDS_2026-10-16.md) and
[explorer gap register](docs/research/explorer-phase-18/RESEARCH.md) are dated research snapshots.
Their “next,” “open” and “unrun” labels must be read at those revisions. The
[documentation errata](docs/documentation-audit-2026-10-19/ERRATA.md) maps superseded statements
to subsequent evidence. Earlier model captures, incident simulations and recovery experiments
retain their own controls and denominators.

Historical attestation research through `v2.54.1` remains available in
[RESEARCH_HISTORY.md](RESEARCH_HISTORY.md). Stage 5Q coverage remains 1,438/23,332 (6.2%);
Stage 5R adds zero discharged cells; Stage 5S witness independence remains unproven. New agent
experiments do not change these measurements. The original device roadmap is preserved exactly
in [DEVICE_ROADMAP.md](DEVICE_ROADMAP.md); application package version `0.4.18` is a separate line.

The [grant proposal](docs/openai/PROPOSAL.txt) remains an owner-review draft. Existing live results
are evidence available to a future application, not approval of its budget, eligibility or submission.
Use the [current primary-source map](docs/documentation-audit-2026-10-19/SOURCES.md) for applicable
2026 guidance. Standards alignment requires evidence for each requirement; no universal compliance,
external endorsement or funding outcome is asserted.

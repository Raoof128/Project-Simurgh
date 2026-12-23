# Integration and evidence matrix

**Updated 21 December 2026.** This matrix describes the repository's implemented surfaces,
recorded validation and unsupported extensions. “Integrated” means the named path was exercised
under the linked experiment; it does not mean arbitrary provider, tool or deployment compatibility.
Use [CONTRIBUTING](../CONTRIBUTING.md) for setup and [the reviewer guide](REVIEWER_INDEX.md)
for study-specific denominators.

## Authorization continuity in December

The [Phase 20 implementation](../tools/assurance-continuity/README.md) shares one
host policy across adapters. Python 3.12 and SQLite suffice for its [offline replay](../README.md#replay-phase-20-offline).
The host owns permissions, worker identity and the receiver. It checks the proposal and
reserves a slot together. A separate release step still matters.

| Interface                                                                                  | What ran                                                                                     | Coverage limit                                                             |
| ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| [Claude Messages](research/continuity-phase-20/CLAUDE_RESULTS.md)                          | Live client tools across 14 IDs. Sonnet 5.5 and Opus 5.5 completed 384 paired cases.         | Six original assignments unobserved. Interrupted pilot separate.           |
| [OpenAI Responses](research/continuity-phase-20/RESULTS.md#separate-live-openai-extension) | 47 requested text IDs, 34 returned IDs and 768 paired cases including GPT-6.3 Astra.         | Three blocked proposals in separate screens. Other service types excluded. |
| [JSON proposals](../tools/assurance-continuity/adapters/json_proposal.py)                  | Local conformance tests without native tool IDs.                                             | Test each new model and interface before claiming support.                 |
| [Ledger and receivers](../tools/assurance-continuity/ledger.py)                            | Scripted withdrawal timing, shared capacity, crash checks and local receiver reconciliation. | One task per store, a logical clock and simulated delivery.                |

The [model tables](research/continuity-phase-20/MODELS.md) distinguish switches from
unchanged controls. No automatic provider fallback or pretraining control was tested.
The [explorer](../tools/simurgh-explorer/README.md) opens on the November Phase 19 packs.
Its [Queue view](../tools/simurgh-explorer/README.md#inspect-the-distributed-queue) and
`queue` CLI expose the Phase 20 and 21 archive, including the separate OpenAI comparison.
The operator can also monitor a local broker. A status sample covers the store alone.
Its Phases view and `phases` CLI list every phase with its sealed files and commands, and
its Limits view and `limits` CLI show the Phase 22 study.
The [live runner](../tools/assurance-live/README.md) puts eleven of these applications in front of
each OpenAI model, and the Live view and `live --follow` show the run while it happens.

## Agent research and evidence inspection

The following rows describe earlier studies and their recorded environments.

| Component                   | Implemented and measured surface                                                                                           | Runtime / evidence                                                                                                                                                                                             | Boundary and outstanding work                                                                                                                                                    |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OpenAI Responses            | Native function-call proposals, read-tool roundtrip and host lifecycle update; separately frozen developer-role correction | [Transfer](research/transfer-phase-17/RESULTS.md), [correction](research/provider-role-phase-17b/RESULTS.md); archived `gpt-6-luna` capture                                                                    | Original eight declines retained; correction 2/3 authorized completions and 5/5 restricted declines. No general model ranking or provider IAM validation                         |
| OpenAI Agents SDK           | Native approval interruption/resume, serialized state and local tool dispatch                                              | SDK `0.23.1`, OpenAI client `3.31.0`, Python 3.12 in [hash-locked requirements](../tools/assurance-sdk/requirements.lock); [SDK](assurance/sdk/README.md) and [workflow](assurance/workflow/README.md) studies | Tested approval/tool fixture only. Latest online SDK features are not automatically present in the pinned environment; built-in/hosted tools need their own enforcement analysis |
| LangGraph                   | Interrupt/approval, edited decisions, checkpoint persistence and process restart in declared workflows                     | LangGraph `1.2.15` in the same lock; [workflow study](assurance/workflow/README.md)                                                                                                                            | Checkpoint persistence is not atomicity of an arbitrary external side effect or universal workflow recovery                                                                      |
| Local Meta model            | Captured `Llama-3.2-3B-Instruct` tool proposals replayed under three controls                                              | [Phase 17 corpus/results](research/transfer-phase-17/RESULTS.md); model acquisition is unnecessary for replay                                                                                                  | Different tool interface from Luna; known internal families and clustered repeats; source/model terms remain separate                                                            |
| Composed host controls      | Signal, context/delegation, credential/session and shared-budget checks around an owned receiver                           | [Composition](../tools/assurance-composed/composition.py), [Phases 9–10](research/composition-phase-9/RESULTS.md) and [transfer](research/transfer-phase-17/RESULTS.md)                                        | Host/issuer/admin/storage/receiver trusted. No claim against a compromised host or arbitrary external service                                                                    |
| Redis effect recovery       | Conditional writes, ambiguous success handling, GET-only reconciliation and AOF restart                                    | Redis 8.10.2 in the [19-case study](assurance/redis/README.md); [persisted workflow](assurance/workflow/README.md)                                                                                             | Same-host synthetic effects; no distributed failover or power-loss durability claim                                                                                              |
| Linux isolation             | Owned worker/service seccomp and descriptor restrictions with retained negative controls                                   | [Egress](assurance/egress/README.md), [isolation](assurance/isolation/README.md), [HF composition](assurance/hf-containment/README.md)                                                                         | Bootstrap and preconnected peers are trusted; no complete sandbox or general content-release guarantee                                                                           |
| Alerts and credentials      | Signed synthetic alerts, monitor leases, stop/hold state, rotation/revocation/session fixtures                             | [Signals](research/signals-phase-6/RESULTS.md), [credentials](research/credentials-phase-8/RESULTS.md), [local review](research/PHASE_8_REVIEW_2026-10-19.md)                                                  | Authenticated live-provider alert delivery/fetch and owned-provider identity lifecycle are outstanding                                                                           |
| Evidence export             | Allowlisted Phase 14 projection and separate source-based verification                                                     | [Export tool](../tools/assurance-export/README.md); public inspection uses Python standard library; full verification needs pinned dependencies/history                                                        | 144 Phase 10 outcomes; omitted content prevents original authorization reconstruction; hashes/ordinal IDs remain linkable                                                        |
| Human dashboard / agent CLI | Shared query core, filtering, selected detail, JSON import/export and local source search                                  | [Explorer](../tools/simurgh-explorer/README.md); Node 24 or 26, React 19/Vite 7 UI with its own package lock                                                                                                   | Separate replays verify archives. Outcomes shows 288 transfer branches or 144 historical rows. Python 3 required. Chrome checks keyboard use, contrast and sizing.               |
| Inspect AI                  | Optional task/scorer adapter for the original deterministic instrument; mock-provider smoke                                | [Inspect guide](../tools/openai-readiness/inspect/README.md) and its pinned requirements                                                                                                                       | No new live benchmark, external dataset acceptance or independent validation                                                                                                     |
| AgentDojo                   | Historical Stage 3H transport/enforcement adapter and local fixtures                                                       | [Adapter](../tools/agentdojo-simurgh-adapter/README.md); 181 local pytest cases in the [October smoke](research/smoke-validation-2026-10-19/RESULTS.md)                                                        | Local adapter tests are not a new external AgentDojo campaign; supported server entry points retire the legacy live gateway                                                      |
| MCP / OAuth                 | Reference requirements inform current threat analysis                                                                      | [Primary-source map](documentation-audit-2026-10-19/SOURCES.md)                                                                                                                                                | No complete MCP server, OAuth authorization-server conformance or provider credential lifecycle certification is claimed                                                         |

Version numbers above identify the committed experimental environment, not a recommendation to
upgrade or a claim that they are the latest available versions. Reproduce first; evaluate upgrades
as separate changes. The root application package (`0.4.18`), research tags (through `v2.54.1`)
and explorer package (`0.2.0`) are distinct version lines.

## Device, browser and historical surfaces

| Surface                             | Available evidence                                                                                               | Limit                                                                                                                                        |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| macOS node and daemon               | [Native workflow](../.github/workflows/provider-transfer-native.yml); latest receipt has 2 node + 8 daemon tests | Requires actual macOS/Swift. Tests do not establish interactive capture behavior, notarization or hardware-backed identity                   |
| Windows daemon and affinity fixture | Same workflow: 11 tests and fixture compilation                                                                  | Requires Windows/.NET 8. No fresh interactive capture, service installer, MDM or Intune validation                                           |
| Linux daemon                        | [Build/run guide](../tools/simurgh-daemon-linux/README.md); 34 Rust tests including four real-Xvfb cases         | X11 fixture behavior is not complete Wayland/compositor coverage; the old Stage 2.7 matrix predates Stage 2.8 Linux support                  |
| Browser proof parity                | Strict `scripts/check-browser-parity.mjs` writes a fresh receipt                                                 | Latest local command exits 1 with managed navigation blocked. Node/portable/Python agreement does not establish browser execution            |
| Historical academic server          | Counts-oriented telemetry, human review recommendations, scoped privacy policy                                   | Metadata is untrusted and heuristics are not calibrated misconduct probabilities. Optional narrative API use has separate data/cost scope    |
| Legacy helper / live gateway        | Current supported server routes return HTTP 410                                                                  | Archived modules are preserved. Legacy helper reads identifiers and samples capture pixels; do not apply modern counts-only exclusions to it |
| Stage 4/5 attestations and Lean     | Frozen stage packs, source gates and model-level proofs                                                          | Key-relative integrity does not prove truthful execution or independent custody. Lean models do not prove all runtime implementations        |

Native CI sources, the Linux repaired implementation and older publication freezes differ.
The [October validation report](research/smoke-validation-2026-10-19/RESULTS.md) records these
revisions and verifies which native paths remained unchanged. No source revision is upgraded
merely because documentation now links a newer receipt.

## Operational handoff

For December, use the [Phase 20 reviewer instructions](REVIEWER_INDEX.md#review-phase-20-first).
For October, use the [owner/classmate handoff](research/CONTINUATION_HANDOFF_2026-10-19.md) for independent
reproduction. It separates current-branch replay from old downloadable bundles. Supply public
commit/root identifiers through a trusted channel; never put credentials in a review receipt.
For Phase 19, use the [operator handoff](research/provenance-phase-19f/HANDOFF.md).
Keep unknown effects, failures and unsupported capabilities explicit. A stop prevents admission
under the tested contract; it cannot reverse an already completed effect.

See [SECURITY](../SECURITY.md), [PRIVACY](../PRIVACY.md) and the
[source applicability map](documentation-audit-2026-10-19/SOURCES.md). The repository's primary
license is AGPL-3.0-or-later; individual packages/manuscripts/dependencies carry additional
metadata and terms. This matrix changes no license and supplies no compliance certification.

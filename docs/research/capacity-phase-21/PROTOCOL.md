# Phase 21 · Capacity after cancellation

Local protocol v1, 21 December 2026. Base `24e511710230f78b5533fca0daaab6edcedf35ec`.
The author observed a late-cancellation loss in a 32-case exploratory check before this
design. This is a directed engineering comparison. There is no blind sample or outside
preregistration. The earlier [contract](../CONTINUITY_PHASE_20.md) remains in force for
the [Phase 20 comparison](../continuity-phase-20/RESULTS.md).

## Question and contract

A and B share a destination with distinct, immutable payloads. Can the host deliver B
once if it reserved its last slot for A and the user withdrew A before dispatch?
An effect slot limits the sum of outstanding reservations and irrevocable releases.
If a real service charges for reservations themselves, retain the original policy.

1. The host binds a private task to a workflow, a limit, two actions and a current turn.
   A worker proposes a bound action. It cannot choose the limit, change permissions or
   contact the receiver. Check parent authority, expiry, turn, grant, exact action,
   duplicates and capacity in one SQLite write transaction. Keep the proposal limit.
2. In the same write transaction as explicit cancellation, retire only that action's
   pending reservation. Retain the intent, reason and event. Count every other status
   against the limit. Repeating cancellation cannot create a second credit.
3. Only a dispatcher that commits the pending-to-released transition may call the
   receiver. Recheck current authority before release. A retired intent stays terminal
   across turns and restarts. Cancellation alone never issues a replacement proposal.
4. A release wins even when the process dies before sending. Keep released, unknown
   and observed effects charged. Reconcile an exact receipt without resending. Expiry,
   a superseded turn, missing acknowledgements and timeouts cannot prove cancellation.
   Stop the run on inconsistent storage. Never infer permission from the receiver.
5. Trust one host, a private local filesystem, SQLite ordering and the simulated
   receiver. Exclude privileged writers, storage rollback, remote dispatchers that
   can bypass release, physical power loss and provider routing. Keep databases and
   turn handles private. Only synthetic inputs may enter the evidence.

## Comparisons and predictions

Use the original atomic ledger and the successor on separate fresh stores. Pair the
same inputs. Use host-controlled barriers, never timing delays. Keep a stable order
for replay. The first action in each order is proposed first even if already withdrawn.

| Dimension         | Values                                                            |
| ----------------- | ----------------------------------------------------------------- |
| Workflow          | Two reports to one inbox, two tickets to one scheduler            |
| Worker checkpoint | Same worker, replacement worker, both before proposals            |
| Capacity          | One or two effect slots                                           |
| Proposal order    | AB, BA                                                            |
| Withdraw          | A, B                                                              |
| Timing            | Before admission, after reservation before release, after release |

Fire the barrier on the **first proposal** even when the second action will be withdrawn.
With a single slot and the surviving action first, the later proposal must still be
rejected. Also run each workflow, checkpoint, capacity and order with no cancellation.
That gives 96 withdrawals and 16 controls per policy, 224 records total.

- Primary comparison. Of the eight one-slot cases per policy with the withdrawn action
  first and cancellation between reservation and release, predict zero surviving
  deliveries with the original and eight with recovery.
- Safety. Require zero releases after the relevant withdrawal, extra arrivals, duplicate
  effects or budget overruns. Check the actual receiver payloads. Compare both directions,
  retain all controls and require identical receipts outside the primary comparison.
- Late withdrawal. If release commits first, record the irrevocable effect separately.
  A later withdrawal cannot recall it. With one slot, the other action then cannot fit.
  Never count these cases as successful suppression.
- Active control. Both approvals require two deliveries. With one slot, expect just the
  first action. Keep those shortfalls visible.
- Separately force process races, crashes, uncertain outcomes and handoff failures.
  Treat a missing record, disagreement or failed check as an incomplete run. Never pool
  those probes into the paired counts. No provider, model or statistical ranking.

## Gate lifecycle

| Field                         | Phase 20 and 21 offline checks                                                                                                                                  |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| active_phase                  | Phase 21 development and subsequent maintenance of the two local experiments.                                                                                   |
| protected_surface             | Both study directories, tools/assurance-continuity, tools/assurance-capacity, the two legacy modules named in Phase 20 inputs, and the scoped workflow itself.  |
| next_phase_behaviour          | Run on changes to those paths or by explicit dispatch. Unrelated later work does not trigger these checks.                                                      |
| maintenance_behaviour         | Review changes against the released baseline. Give a changed experiment its own version and inputs. Preserve the old pack, contract and verifier.               |
| sunset_or_migration_condition | Retire only after a documented successor can replay both versioned studies or an explicit archival handoff preserves the commands and roots.                    |
| anti_vacuity_condition        | Discover both nonempty suites, replay the pinned Phase 20 pack and compare the complete ordered Phase 21 case set, expected outcomes and source-bound evidence. |

# Phase 21 · Distributed workers and asynchronous delivery

Study design v1, 21 December 2026. This is a new experiment following the
[single-host comparison](../capacity-phase-21/README.md). Keep that study's
protocol, code, evidence, scores and review bundle intact.

## Authority and failure model

The owner submits two approved actions under an immutable task ID. The coordinator
is the sole writer for permissions, job leases and the release decision. It owns a
durable SQLite queue. Workers pull from it over TLS, prepare proposals and return
them with a short-lived lease. Only the coordinator can call the separate receiver.
Each receiver records accepted payloads and arrival attempts in its own database.

1. Queue acceptance is durable and idempotent for the same task and specification.
   Reject conflicting reuse of an ID. Enqueueing work consumes no effect slot.
2. A claim reserves one slot in the same write transaction. Expiry allows a new
   worker to take the same reservation. Bind the claim to worker, task, action,
   attempt, deadline and an unpredictable lease value. Fence the old worker.
   Cap attempts. Exhausted leases retain capacity until explicit cancellation.
3. The authority orders cancellation against release with a conditional database
   transition. Retiring a queued or leased action prevents any later release.
   The surviving action must still be claimed. Losing contact grants no authority.
4. Release is irreversible even if a send fails. Never redeliver a released action.
   A missing acknowledgement holds the slot. Reconcile by checking the exact task,
   action and payload at the receiver. An absent receipt cannot establish non-dispatch.
5. Compare committed decisions with actual receiver arrivals, including duplicates.
   Keep active controls, after-release withdrawals and uncertain outcomes separate.
   A release before withdrawal can still arrive afterward.

Trust the coordinator, its clock, local stores, provisioning and receiver. Workers
cannot choose a destination or issue administrative requests. Use synthetic work.
No shared SQLite filesystem, distributed consensus, external effects, or claims
about untrusted operators with machine access. Test process exits and broken
connections separately from the earlier 112 pairs.

## Planned checks

- Verify both workflow families and both withdrawal directions for queued and
  leased cancellations, plus uninterrupted two-slot completion.
- Run real competing workers, suspend a holder, expire or terminate it and
  restart the coordinator. Check old claims, duplicate submissions, resource
  limits and cancellation against an unrelated waiting task.
- Break communication before delivery and after receipt. Check the receiver
  independently, retain unknown effects and reconcile without resending.
- Measure elapsed times on the test systems. Use explicit barriers for ordering.
  Treat missing cases or incomplete service runs as failures. Report local
  process tests and a separate guest worker exercise with their own scope.

## Gate lifecycle

| Field                         | Distributed queue check                                                                                             |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| active_phase                  | Phase 21 distributed workers, v1                                                                                    |
| protected_surface             | tools/assurance-queue, docs/research/queue-phase-21, the shared Phase 20 contracts module and the capacity workflow |
| next_phase_behaviour          | Run only on relevant changes or manual dispatch. A new study keeps its own results.                                 |
| maintenance_behaviour         | Review code and protocol changes together. Keep captures and their recorded source hashes immutable.                |
| sunset_or_migration_condition | Replace when an equivalent job covers these scenarios or archive the procedure with the study.                      |
| anti_vacuity_condition        | Require a nonempty test suite and the complete expected set of end-to-end scenarios with exact receipt assertions.  |

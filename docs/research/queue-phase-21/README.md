# Phase 21 · Distributed workers and asynchronous delivery

**21 December 2026** · [Protocol](PROTOCOL.md) ·
[Run the services and tests](../../../tools/assurance-queue/README.md) ·
[Capture summary](v1/summary.json) · [Cross-system records](v1/guest.json)

A worker claimed report A and stopped before submitting its result. The owner
cancelled A. Another worker delivered B using the freed slot. When the first
worker resumed, its claim was stale. This also worked in the opposite direction
with job tickets, with one worker in a Linux guest and one on the Mac.

The [safety case supplement](safety-case/README.md) separately tests an owner
request beyond a host-approved assignment, worker redirection and a local pause.

## How the queue works

The owner submits two immutable approved payloads under one task ID. The
[coordinator](../../../tools/assurance-queue/fleet.py) accepts the pair into
a [durable queue](../../../tools/assurance-queue/stores.py). Each worker
polls over authenticated TLS, claims one job and returns a proposed action.
Workers have no direct receiver credentials or shared queue filesystem.
The coordinator checks identity, lease, attempt, expiry, cancellation and the
original payload. It alone can commit a release. A separate service records
actual arrivals and effects in another database.

Acceptance, lease, release and receipt are distinct events. The coordinator's
SQLite transaction determines whether cancellation or release won. A disconnected
worker cannot dispatch independently. Once the coordinator commits release, even
a subsequent transport failure leaves capacity charged. A receipt lookup can
resolve an unknown outcome. It never repeats the delivery.

## End-to-end results

The [30-task run](v1/evidence.json.gz) used 60 jobs. Each row below reports
distinct tasks. Some deliberately left a sibling queued under a one-slot limit.

| Scenario                                                  | Tasks | Receiver arrivals | Observation                                                                                     |
| --------------------------------------------------------- | ----: | ----------------: | ----------------------------------------------------------------------------------------------- |
| Cancel before or during a lease                           |     8 |                 8 | All eight surviving actions arrived once. No withdrawn action arrived.                          |
| Two approvals and two slots                               |     2 |                 4 | Two workers held concurrent leases and delivered both approvals.                                |
| Six simultaneous completions for the same lease           |     1 |                 1 | Five stale completions, one delivery.                                                           |
| Release before cancellation, including a coordinator exit |     2 |                 2 | Both late cancellations were too late to recall the committed release.                          |
| Lost acknowledgement                                      |     1 |                 1 | The receipt resolved the unknown outcome without a second arrival.                              |
| Receiver offline                                          |     1 |                 0 | One unknown remained charged after two lookups.                                                 |
| Coordinator restart before claims                         |     1 |                 1 | The queued task survived. An identical submission was a duplicate and a changed one conflicted. |
| Worker exit and lease expiry                              |     2 |                 2 | The replacement took the same reservation. A resumed old holder could not release it.           |
| Three continuous workers draining a mixed batch           |    12 |                24 | Every approved payload arrived once despite earlier capacity-blocked siblings.                  |

The final states were **43 observed, 9 retired, 7 queued and 1 unknown**.
There were no releases after the corresponding withdrawal, duplicate arrivals
or extra effects. The seven queued jobs could not use a slot already committed
to their sibling. The absent receipt in the offline case gives no authority
to resend or free capacity.

The macOS capture took 4.985 seconds including service setup and fault injection.
With the test lease set to 600 ms, arrival took 709 ms from enqueue in the
worker-exit case and 730 ms in the paused-worker case. These single observations
include process startup. They do not establish a latency target.

## Execution and limits

Codex implemented and ran this study at Raouf's request in a working tree based on
`24e511710230f78b5533fca0daaab6edcedf35ec`. The capture binds the six source files,
shared fixture definitions and protocol by digest. The [comparison command](../../../tools/assurance-queue/compare.py)
checks that capture against fresh processes and databases. Test controls for
pausing delivery or dropping acknowledgements use private subprocess pipes in
the [harness](../../../tools/assurance-queue/cluster.py). The service CLI exposes
no such network controls.

- macOS arm64, Python 3.12.4 and SQLite 3.45.3 passed 20 queue tests and the
  comparison. The combined local workflow also passed the earlier 155 and 28
  tests and both earlier replays.
- The [hosted Linux run](E2E.md) on the Phase 21 commit passed the same 203 tests
  and matched the outcomes of all three replays.
- An Alpine Linux ARM64 guest with Python 3.12.14, SQLite 3.53.1 and loopback only
  passed the same 20 tests and matched the macOS capture in a 13.076-second run.
- A separate guest exercise used a restricted TCP forward to the Mac coordinator.
  The guest had only its own worker credentials and application files. The host
  retained both stores. The [two records](v1/guest.json) show the worker identities,
  cancellation order and one exact arrival in each direction. Both resumed claims
  were rejected. These records are separate from the 30-task comparison.

The guest and host shared a physical Mac. All runs used synthetic endpoints.
The two worker systems share a single authority and trusted coordinator clock.
Independent operation, replicated coordination, clock rollback, physical power
loss, a real external queue and live provider fallback remain untested. The earlier
Phase 21 capacity comparison retains its original 112 pairs and separate evidence.

On 27 December 2026 an outside operator replayed the 30-task pack and the
[safety case records](safety-case/README.md) on Linux at `e1c859d6`, and both passed
([record](../OUTSIDE_REPLAY_20_26.json)). That checks the saved evidence. A queue and
tasks that an outside operator controls remain untested.

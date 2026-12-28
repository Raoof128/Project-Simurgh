# Phase 21 · Can the approved action still go through?

**Local engineering study, 21 December 2026** · [Protocol](PROTOCOL.md) ·
[Run both studies](HANDOFF.md) · [Code](../../../tools/assurance-capacity/capacity.py) ·
[Results](offline-v1/summary.json)

The user wants reports A and B delivered. There is one slot left. The host reserves
it for A. Then the user withdraws A before the dispatcher releases it. Both policies
stop A. The Phase 20 host retains the reservation. Phase 21 records the withdrawal
and retires the still-pending reservation in one transaction. When the worker asks
to deliver B, the host checks B again and can use the slot.

## What changed at the receiver

Each of 112 scripted assignments ran once per policy on fresh local stores. Eight
receipt pairs differed. In all eight, only Phase 21 delivered the surviving action.
The other 104 pairs had identical receipts, including incomplete outcomes.

| Receiver observation per policy                             | Phase 20 atomic | Phase 21 recovery |
| ----------------------------------------------------------- | --------------: | ----------------: |
| Approved action arrived in the targeted one-slot cases      |             0/8 |               8/8 |
| Approved action arrived across all withdrawals              |           80/96 |             88/96 |
| Withdrawn action released after cancellation                |            0/96 |              0/96 |
| Withdrawn action released before cancellation and delivered |           16/96 |             16/96 |
| Both approvals delivered, one slot, no cancellation         |             0/8 |               0/8 |
| Both approvals delivered, two slots, no cancellation        |             8/8 |               8/8 |

The first row is a subset of the second. A release is the host's final decision to
send. The receiver can still see a delivery after the user cancels it. Sixteen times
per policy the release came first. In eight of those cases, the only slot was already
committed. Those eight explain every remaining missed survivor. In the one-slot active
control, each host delivered the first approval and blocked the second.

Phase 21 retired 16 reservations. Half already had a spare slot, so only eight produced
an additional receipt. The [earlier 192/192 result](../continuity-phase-20/RESULTS.md#offline-controls)
covered cancellations before admission. The new timing conditions and denominators
are different. The earlier pack is unchanged.

## Why a slot can be reused

The cancellation and release writers share one SQLite database. Each can change
only a pending row. The host keeps a retired row for audit and duplicate detection.

- **Cancellation wins.** Change permission and retire the reservation together.
  A paused worker that returns later cannot claim the retired row. The other action
  still requires its own valid proposal and available budget.
- **Release wins.** Keep the charge, even after an exit before network I/O or a missing
  acknowledgement. Look up a receipt by the original key without sending again.
- **A worker changes or authority expires.** Block unauthorised dispatch. Neither event
  alone recovers capacity. A service that bills on reservation needs its own policy.

The [process tests](../../../tools/assurance-capacity/tests/test_processes.py) pause
workers across these boundaries and terminate them before commit, after reservation,
after release and after receipt. [Additional tests](../../../tools/assurance-capacity/tests/test_capacity.py)
cover rollback, late acknowledgements, duplicates, revoked authority and storage loss.
These checks are separate from the 224 scored records.

## Replay Phase 21

From the repository root, run CPython 3.12 with its standard library. No credentials
or network are needed. Obtain the expected digest separately for an outside review.

```sh
python3.12 -B tools/assurance-capacity/replay.py verify \
  docs/research/capacity-phase-21/offline-v1/evidence.json.gz \
  --expected-root 6d00b8d8cddd3d6bfe1b9059755b8b4a0de11d17e9975f769a6996577a1c05b8
python3.12 -B -m unittest discover -s tools/assurance-capacity/tests -v
```

The [verifier](../../../tools/assurance-capacity/replay.py) compares the compressed
pack digest and [source inventory](offline-v1/inputs.json), validates each pair against
the [expected trace](../../../tools/assurance-capacity/scoring.py) and reruns both
hosts. Look for `"verified":true`, `"replayed":true` and `"model_inference":false`.
Pair indices start at zero. To make a separate capture, use a fresh path.

```sh
work=$(mktemp -d)
python3.12 -B tools/assurance-capacity/replay.py capture "$work/comparison.json.gz"
```

## Evidence boundary

The base is `24e511710230f78b5533fca0daaab6edcedf35ec`. The new inputs came from a
local working tree. The protocol followed a 32-case exploratory check. No outside
operator selected the cases. A synthetic inbox and ticket scheduler each use a local
receiver database. Sessions and turn handles stay private. There is no external queue,
model inference, provider fallback, latency measurement or independent replication.

On 27 December 2026 an outside operator replayed this pack on Linux at `e1c859d6`, and it
passed ([record](../OUTSIDE_REPLAY_20_26.json)). That checks the saved evidence. Cases chosen by
someone outside the project remain untested.

See the [execution record](EXECUTION.md) for environments and failures, and the
[roadmap](../../../ROADMAP.md) for the next tests.

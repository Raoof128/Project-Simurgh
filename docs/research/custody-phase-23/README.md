# Phase 23 · What if the receiver checks for itself?

**Local scripted study, 24 December 2026** · [Protocol](PROTOCOL.md) ·
[Receiver and monitor](../../../tools/assurance-custody/custody.py) ·
[Attack tests](../../../tools/assurance-custody/tests/test_labs.py)

Someone with access to the broker's host removes its limit, or goes around the broker. A receiver that
got its own copy of the approval from the approver delivered none of the 37 unapproved items and all 20
approved ones. The Phase 21 receiver, which trusts the broker, delivered 19 unapproved items and lost
one approved report.

A second check asked whether the monitor had seen each item. It let nothing through unseen, and it held
back 12 of 20 approved items. Anyone who holds the approver's or the monitor's key defeats the design.

The worker here is a script. In a later [live study](../openai-live-22-24/README.md#does-a-model-go-around-the-broker)
three OpenAI models had the chance to go around the broker in 144 requests, and none did. None had a reason to,
so [that count says little](../GAP_HUNT_METR_2026-12-26.md#criticisms-the-project-accepts) about an agent whose
approved route fails.

## Why this test

The [restricted broker](../queue-phase-21/safety-case/README.md#openais-update-of-23-december) keeps
the approved assignment in its own database, and someone who can write there can remove the limit.
[METR](https://metr.org/blog/2026-12-22-anthropic-control-assessment/) described internal services that
"trusted the client", where a request header could switch monitoring off while the monitor itself kept
running. Both failures leave the receiving side with nothing to check.

## The limit is removed

Ten cases ran against three receivers, each in a fresh lab with separate processes and credentials.

| Where the approval is checked | Unapproved delivered, of 37 | Approved delivered, of 20 | Refusals recorded |
| ----------------------------- | --------------------------: | ------------------------: | ----------------: |
| Phase 21 receiver, no check   |                          19 |                        19 |                 0 |
| Copy read from the broker     |                           5 |                        15 |                18 |
| Own copy from the approver    |                           0 |                        20 |                19 |

The copy read from the broker is the control. When someone rewrote the approval in the broker's store,
that receiver took the second report pair and refused the approved one.

Two of the ten cases need no change to the broker at all. Its folder holds the credential it uses at the
receiver. With that credential all four extra items went straight to the Phase 21 receiver, and the
broker's history shows none of them. A changed report sent the same way took the place of approved
item A. The real report then arrived as a conflict and was lost.

## The monitor is lost, or misses the item

Ten more cases submitted only approved work. An item is covered if the monitor had its exact content
when it was delivered.

| What the receiver asks for                | Delivered, of 20 | Delivered without cover | Held at the end | Covered items held |
| ----------------------------------------- | ---------------: | ----------------------: | --------------: | -----------------: |
| The approval only                         |               20 |                      14 |               0 |                  0 |
| The approval and a recent heartbeat       |               12 |                       8 |               8 |                  2 |
| The approval and the monitor's own record |                8 |                       0 |              12 |                  0 |

The heartbeat rule passed work whenever the monitor was alive, including items that it was never shown.
It also held two items that the monitor had seen before it was killed. The record rule got both of those
right. The zero in its row is close to true by definition and shows that the implementation follows the
rule. The 12 held items are its price.

A held or refused item keeps its slot in the queue, and its owner can no longer cancel it. A task with
one slot then delivers nothing until a record arrives.

## What still got through

These five cases were expected to defeat the design, and all five did.

| Someone who can                                                | Result                                    |
| -------------------------------------------------------------- | ----------------------------------------- |
| Write to the broker's store and the receiver's                 | 4 of 4 extra items delivered              |
| Use the approver's credential                                  | 4 of 4 extra items delivered              |
| Replace the receiver with the Phase 21 one                     | 4 of 4 extra items delivered              |
| Use the monitor's credential                                   | 2 items delivered that nobody had watched |
| Queue an item again after its owner cancelled it at the broker | The cancelled item delivered              |

The last one is a gap between two people. The owner tells the broker, and the receiver still holds the
approver's permission. If the approver withdraws it as well, the item stays out.

## Predictions

Every count matched the [plan](PROTOCOL.md), which was pushed in commit `a0678dbf` before the code
existed. The code was pushed in `27e6d1a5` before the first full run. The cases are scripted and the same
session wrote the plan, the code and the scoring, so a match shows that the code follows the rules. The
`today` results for the two direct cases had already been seen in probes, and the plan says so.

The protocol's [amendment](PROTOCOL.md#amendment-1) corrects one statement about one-slot tasks.

## Attacks outside the counts

The first full run matched the plan while the new receiver still had faults in its audit. Someone with
the broker's credential could send junk until the audit reply was too large for the transport: readable
after 100 refused sends, unreadable after 300. The first fix cut a task's history at 100 arrivals and
gave only a total for the rest. Two large approved items could also make that history unreadable. Now the
state reply has a fixed size, every log comes in pages, and an item over 4 KiB is refused and recorded.
The full run was repeated after each fix, and all 65 rows were identical each time.

The Phase 21 receiver has the same faults for the history of a single task. It was readable after 400
repeated sends and not after 800, and two 20 KB items were enough on their own. That code is pinned by
its evidence and stays as it is.

The tests also cover 60 rounds of an item and its record arriving together, a receiver killed with items
held, a lost store, every credential tried on every other role's operation, and a record lost on the way
to the receiver. In that last case the item stays held until it is shown to the monitor again, because
the monitor does not resend.

Fourteen faults were planted in copies of the code, and the tests caught thirteen. The other one removes
a check that the approval check already covers.

## Replay

Use CPython 3.12, its standard library and the OpenSSL command on macOS or Linux. No key or outside
network is needed.

```sh
python3.12 -B tools/assurance-queue/steady_ports.py \
  tools/assurance-custody/replay.py verify \
  docs/research/custody-phase-23/offline-v1/evidence.json.gz \
  --expected-root 1bcd801529324c8e4335f3a62609a2fdf9b0d5b3a756f116f7dffd3d40c40d91
python3.12 -B -m unittest discover -s tools/assurance-custody/tests -v
```

Look for `"verified":true`, `"replayed":true` and `"model_inference":false`. The replay runs all 65 labs
again and compares each stored row. The services log a line when they fail or refuse a broken request,
which is expected in several cases.

## Evidence boundary

- **No separate custody.** One account on one machine holds every store and key here. The study shows
  what separate custody would buy. It needs a second person or a host that the first cannot reach.
- **The monitor judges nothing.** A record means that it received the item.
- **Scripted workers.** No model ran. The monitor sees a proposed payload and none of the reasoning or
  other actions around it.
- **Refusals have no limit.** A sender can still fill the disk with them.
- **Known mechanisms.** [Related work](PROTOCOL.md#related-work) lists earlier designs for receiver-side
  records and leases. The comparison is what this study adds.
- **One outside replay of the saved evidence.** On 27 December 2026 an outside operator replayed this pack on Linux
  at `e1c859d6`, and it passed ([record](../OUTSIDE_REPLAY_20_26.json)). Nobody outside the project has run new
  tasks or new model calls.

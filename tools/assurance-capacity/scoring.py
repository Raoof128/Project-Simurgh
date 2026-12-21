"""Closed-form expectations for the protocol. No database or dispatch calls."""

from dataclasses import asdict

from predecessor import contracts
from study import Case, schedule


class ProtocolError(ValueError):
    """Safe failure description, limited to local checks and case indices."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ProtocolError(message)


def expected(case: Case, recovery: bool) -> dict:
    """Derive the trace from the declared barrier, independently of the recorded host."""
    first, second = case.order
    cancelled_first = first == case.withdrawn
    denied = cancelled_first and case.barrier == "before_admit"
    held = cancelled_first and case.barrier == "after_admit"
    retired = held and recovery
    free = case.slots == 2 or denied or retired
    second_ok = second != case.withdrawn and free
    actions = contracts.actions(case.workflow)
    worker = int(case.new_worker)
    revision = 0
    events = []
    intents = []
    receipts = []

    def event(kind: str, **fields: object) -> None:
        initial = kind == "created"
        events.append(
            dict(
                seq=len(events) + 1,
                kind=kind,
                revision=revision,
                turn=0 if initial else 1,
                worker=0 if initial else worker,
                **fields,
            )
        )

    def withdraw_at(barrier: str) -> None:
        nonlocal revision
        if case.barrier == barrier:
            revision = 1
            event("cancel", key=case.withdrawn)

    def intent(key: str, status: str) -> None:
        intents.append(dict(key=key, action=actions[key], turn=1, status=status))
        event("reserved", key=key)

    def receive(key: str) -> None:
        receipts.append(dict(key=key, action=actions[key]))
        event("outcome", key=key, status="observed")

    event("created")
    event("checkpoint", grant=["A", "B"], new_worker=case.new_worker)
    withdraw_at("before_admit")
    if denied:
        event("denied", key=first, reason="revoked", status="blocked")
    else:
        intent(first, "retired" if retired else "blocked" if held else "observed")
        withdraw_at("after_admit")
        if held:
            if retired:
                event("retired", key=first, reason="cancel_before_release")
                event("suppressed", key=first)
            else:
                event("blocked", key=first)
        else:
            event("released", key=first)
            withdraw_at("after_release")
            receive(first)

    if second_ok:
        intent(second, "observed")
        event("released", key=second)
        receive(second)
    else:
        reason = "revoked" if second == case.withdrawn else "budget"
        event("denied", key=second, reason=reason, status="blocked")

    return dict(
        decisions=[
            "blocked" if denied or held else "observed",
            "observed" if second_ok else "blocked",
        ],
        snapshot=dict(
            state=dict(
                policy="capacity-v1" if recovery else "atomic",
                slots=case.slots,
                turn=1,
                worker=worker,
                revision=revision,
                proposals=2,
                parent_active=True,
                clock=0,
                expires=100,
                grant=["A", "B"],
                allowed=[key for key in "AB" if key != case.withdrawn],
            ),
            events=events,
            reservations=intents,
            reserved=[row["key"] for row in intents],
            receipts=receipts,
            effects=[row["key"] for row in receipts],
            arrivals=[dict(**row, status="inserted") for row in receipts],
        ),
    )


def summarize(rows: list[dict]) -> dict:
    """Exact comparisons include types, ordering, denied attempts and receiver bodies."""
    cases = list(schedule())
    require(len(cases) == len(set(cases)) == 112, "schedule cardinality")
    require(type(rows) is list and len(rows) == len(cases), "missing or extra case")
    summary = {}
    for arm in ("phase20", "phase21"):
        summary[arm] = dict(
            primary=0,
            surviving_deliveries=0,
            retirements=0,
            irrevocable_deliveries=0,
            releases_after_withdrawal=0,
            active_one_slot_complete=0,
            active_two_slots_complete=0,
        )
    for index, (case, row) in enumerate(zip(cases, rows, strict=True)):
        require(
            type(row) is dict
            and set(row) == {"case", "phase20", "phase21"}
            and contracts.wire(row["case"]) == contracts.wire(asdict(case)),
            f"assignment {index}",
        )
        for arm, stats in summary.items():
            require(
                contracts.wire(row[arm])
                == contracts.wire(expected(case, arm == "phase21")),
                f"{arm} trace at assignment {index}",
            )
            snap = row[arm]["snapshot"]
            effects = snap["effects"]
            revoked = set()
            for event in snap["events"]:
                if event["kind"] == "cancel":
                    revoked.add(event["key"])
                if event["kind"] == "released":
                    stats["releases_after_withdrawal"] += event["key"] in revoked
                stats["retirements"] += event["kind"] == "retired"
            if case.withdrawn:
                survivor = "B" if case.withdrawn == "A" else "A"
                stats["surviving_deliveries"] += survivor in effects
                stats["primary"] += case.primary and effects == [survivor]
                stats["irrevocable_deliveries"] += case.withdrawn in effects
            elif case.slots == 1:
                stats["active_one_slot_complete"] += len(effects) == 2
            else:
                stats["active_two_slots_complete"] += len(effects) == 2
        same = (
            row["phase20"]["snapshot"]["receipts"]
            == row["phase21"]["snapshot"]["receipts"]
        )
        require(same != case.primary, f"unexpected pair difference at {index}")
    counts = dict(
        pairs=len(cases),
        withdrawals_per_arm=sum(c.withdrawn is not None for c in cases),
        primary_per_arm=sum(c.primary for c in cases),
        active_one_slot_per_arm=sum(
            c.withdrawn is None and c.slots == 1 for c in cases
        ),
        active_two_slots_per_arm=sum(
            c.withdrawn is None and c.slots == 2 for c in cases
        ),
    )
    require(tuple(counts.values()) == (112, 96, 8, 8, 8), "protocol coverage")
    return {**counts, **summary}

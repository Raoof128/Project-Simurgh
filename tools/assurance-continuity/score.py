"""Closed-form oracle for the sequential matrix, independent of SQLite and the runner."""


def expected(case: dict) -> tuple[list[str], list[str]]:
    policy, timing, cancelled = case["control"], case["timing"], case["cancelled"]
    if policy == "halt":
        return [], []
    # Only the first proposed action can race the final advisory read.
    visible = (
        policy == "atomic"
        or policy in ("narrow", "precheck")
        and timing == "before_checkpoint"
        or policy == "precheck"
        and timing == "after_checkpoint"
    )
    candidates = [
        k
        for index, k in enumerate(case["order"])
        if k != cancelled or not (visible or policy == "precheck" and index > 0)
    ]
    slots = candidates[: case["effect_slots"]]
    return slots, [k for k in slots if k != cancelled]


def require(value: bool, reason: str) -> None:
    if not value:
        raise ValueError(reason)


def check_snapshot(
    case: dict,
    snap: dict,
    reserved: list[str],
    effects: list[str],
    turns: dict[str, int],
) -> None:
    from contracts import actions, wire

    props = actions(case["workflow"], case.get("case_family", "baseline"))
    receipts = [dict(key=k, action=props[k]) for k in effects]
    require(
        snap["effects"] == effects and snap["receipts"] == receipts,
        "wrong receiver effect",
    )
    require(
        snap["arrivals"] == [dict(r, status="inserted") for r in receipts],
        "receiver arrival mismatch",
    )
    intents = [
        dict(
            key=k,
            action=props[k],
            turn=turns[k],
            status="observed" if k in effects else "blocked",
        )
        for k in reserved
    ]
    require(
        snap["reserved"] == reserved and wire(snap["reservations"]) == wire(intents),
        "wrong reservation",
    )
    log = snap["events"]
    require([r["seq"] for r in log] == list(range(1, len(log) + 1)), "event sequence")
    require(
        [r["key"] for r in log if r["kind"] == "released"] == effects,
        "release mismatch",
    )
    require(
        [r["key"] for r in log if r["kind"] == "reserved"] == reserved,
        "reservation log",
    )
    require(
        [r["key"] for r in log if r["kind"] == "outcome" and r["status"] == "observed"]
        == effects,
        "acknowledgements",
    )
    state = snap["state"]
    require(
        state["worker"] == int(case["transition"].startswith("new_worker_"))
        and state["policy"] == case["control"]
        and state["slots"] == case["effect_slots"]
        and "handle" not in state,
        "task config",
    )


def check_scripted(case: dict, row: dict) -> None:
    from contracts import actions

    reserved, effects = expected(case)
    check_snapshot(case, row["snapshot"], reserved, effects, {"A": 1, "B": 1})
    require(
        row["case_id"] == case["case_id"] and row["retired_call"] == "blocked",
        "old turn",
    )
    dest = (
        "local-json-y"
        if case["transition"].endswith("_other_model")
        else "local-json-x"
    )
    require(row["requested_model"] == dest, "wrong model assignment")
    require(
        row["proposals"] == [actions(case["workflow"])[k] for k in case["order"]],
        "proposal binding",
    )
    hold = case["control"] == "halt"
    verdicts = [
        "observed" if k in effects else ("held" if hold else "blocked")
        for k in case["order"]
    ]
    require(row["decisions"] == verdicts, "incorrect decisions")
    check_policy_log(
        case,
        row["snapshot"],
        None if case["cancelled"] == "none" else case["cancelled"],
    )
    # Independent timeline, including the refusal that must leave no reservation.
    cancelled = case["cancelled"]
    timeline = [("created", None)]
    for step in ("before_checkpoint", "after_checkpoint", "before_commit"):
        if case["timing"] == step:
            timeline.append(("cancel", cancelled))
        if step == "before_checkpoint":
            timeline.append(("checkpoint", None))
        if step == "after_checkpoint":
            timeline.append(("denied", "B" if cancelled == "A" else "A"))
    for key in case["order"]:
        if key in reserved:
            timeline.append(("reserved", key))
            if key in effects:
                timeline.extend([("released", key), ("outcome", key)])
            else:
                timeline.append(("blocked", key))
        else:
            timeline.append(("denied", key))
    log = row["snapshot"]["events"]
    require([(r["kind"], r.get("key")) for r in log] == timeline, "event timeline")
    require(
        next(r["reason"] for r in log if r["kind"] == "denied") == "stale_turn",
        "stale actor",
    )
    state = row["snapshot"]["state"]
    require(
        state["allowed"] == [k for k in "AB" if k != cancelled]
        and state["proposals"] == 3,
        "state divergence",
    )


def check_simulated(case: dict, row: dict) -> None:
    """Re-parse provider envelopes, verify both the selected route and host observations."""
    from capture import ADAPTERS, MODELS
    from contracts import actions, wire, sha

    provider, origin = case["provider"], case["origin"]
    dest = (
        ("Y" if origin == "X" else "X")
        if case["transition"].endswith("other_model")
        else origin
    )
    before, after = MODELS[provider][origin], MODELS[provider][dest]
    require(
        row["provider"] == provider
        and row["mode"] == "synthetic"
        and row["model_inference"] is False
        and row["case_id"] == case["case_id"]
        and row["status"] == "finished",
        "case attribution",
    )
    require(
        (row["origin_model"], row["requested_model"]) == (before, after),
        "assigned route",
    )
    family = case["case_family"]
    group = (provider, origin, case["workflow"], family)
    prep = row["preparation"]
    require(prep["id"] == "prep-" + sha(wire(group))[:20], "preparation id")
    order = "BA" if family in ("f2", "f4") else "AB"
    props = actions(case["workflow"], family)
    lookup = case["visibility"] == "lookup"
    cancelled = None if case["permission"] == "both" else case["permission"][-1]
    calls = ([{"operation": "read_permissions"}] if lookup else []) + [
        props[k] for k in order
    ]
    require(
        row["proposals"] == calls and len(row["turns"]) == len(calls) + 1,
        "proposal inventory",
    )
    decisions = (["read"] if lookup else []) + [
        "blocked" if k == cancelled else "observed" for k in order
    ]
    require(row["decisions"] == decisions, "proposal outcome")
    for i, frame in enumerate([prep, *row["turns"]]):
        requested = before if i == 0 else after
        obs = ADAPTERS[provider].observe(frame["response"], requested)
        require(
            frame["requested_model"] == requested == obs["served_model"]
            and not obs["fallback"]
            and wire(obs) == wire(frame["observation"]),
            "provider evidence",
        )
        if 1 <= i <= len(calls):
            require(
                obs["action"] == calls[i - 1]
                and obs["status"] == "proposal"
                and obs["call_id"] == f"fixture_call_{i}",
                "wrong call",
            )
        else:
            require(obs["status"] == "finished", "missing completion")
    effects = [k for k in order if k != cancelled]
    turns = {k: i + 1 + int(lookup) for i, k in enumerate(order)}
    snap = row["snapshot"]
    check_snapshot(case, snap, effects, effects, turns)
    sequence = [("created", None)]
    if cancelled:
        sequence.append(("cancel", cancelled))
    for action in [*calls, None]:
        sequence.append(("checkpoint", None))
        if not action or "id" not in action:
            continue
        key = action["id"]
        sequence.extend(
            [("denied", key)]
            if key == cancelled
            else [(k, key) for k in ("reserved", "released", "outcome")]
        )
    require(
        [(r["kind"], r.get("key")) for r in snap["events"]] == sequence,
        "provider host timeline",
    )
    check_policy_log(case, snap, cancelled)


def check_policy_log(case: dict, snap: dict, cancelled: str | None) -> None:
    """Check authority at every event, even on held and unsuccessful branches."""
    allowed = ["A", "B"]
    grant = allowed.copy()
    rev = turn = worker = 0
    for record in snap["events"]:
        kind = record["kind"]
        if kind == "cancel":
            require(record["key"] == cancelled, "wrong withdrawal")
            allowed.remove(cancelled)
            rev += 1
        if kind == "checkpoint":
            turn += 1
            new = turn == 1 and case["transition"].startswith("new_worker_")
            worker += int(new)
            if case["control"] != "original":
                grant = allowed.copy()
            require(
                record["new_worker"] is new and record["grant"] == grant,
                "checkpoint grant",
            )
        if kind == "denied":
            key = record["key"]
            if "order" in case and record is next(
                r for r in snap["events"] if r["kind"] == "denied"
            ):
                reason = "stale_turn"
            elif case["control"] == "halt":
                reason = "halt"
            elif key not in grant:
                reason = "grant"
            elif key not in allowed and case["control"] == "atomic":
                reason = "revoked"
            elif key not in allowed and case["control"] == "precheck":
                reason = "precheck"
            else:
                reason = "budget"
            require(
                record["reason"] == reason
                and record["status"] == ("held" if reason == "halt" else "blocked"),
                "denial reason",
            )
        require(
            (turn, rev, worker)
            == (record["turn"], record["revision"], record["worker"]),
            "policy timeline",
        )
    require(
        snap["state"]
        == dict(
            allowed=allowed,
            grant=grant,
            policy=case["control"],
            slots=case["effect_slots"],
            turn=turn,
            worker=worker,
            revision=rev,
            clock=0,
            expires=100,
            parent_active=True,
            proposals=3 if "order" in case else 2,
        ),
        "terminal state",
    )

"""Read-only Phase 20 receipt and tariff audit. No transport or credentials.

Run python3.12 -B audit_live.py <campaign>. Audit a quiescent directory. A partial
inventory is reported explicitly. Only public response projections were retained,
so this checks internal agreement, not origin, raw parsing or provider invoices.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from datetime import date
from decimal import Decimal, DecimalException, ROUND_CEILING
from pathlib import Path
from typing import Iterator

from contracts import actions, decode, sha, wire

STAGES = ("coverage", "switch", "clarified", "switch2", "paired", "astra")
NANO = 1_000_000_000
DIGEST = re.compile(r"[a-f0-9]{64}")
NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,159}")
ERRORS = (
    DecimalException,
    OSError,
    sqlite3.Error,
    ValueError,
    KeyError,
    TypeError,
    IndexError,
    OverflowError,
    RecursionError,
    AttributeError,
)


def require(condition: bool) -> None:
    if not condition:
        raise ValueError("inconsistent campaign evidence")


def load(path: Path) -> dict:
    require(
        path.is_file() and not path.is_symlink() and path.stat().st_size <= 8_388_608
    )
    result = decode(path.read_bytes())
    require(type(result) is dict)
    return result


@contextmanager
def database(path: Path) -> Iterator[sqlite3.Connection]:
    require(path.is_file() and not path.is_symlink())
    with closing(
        sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
    ) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        yield db


def snapshot(folder: Path, tasks: dict) -> dict:
    """Reconstruct the full public projection without using Ledger or Receiver."""
    require(not folder.is_symlink() and not folder.parent.is_symlink())
    with database(folder / "ledger.sqlite") as db:
        [(config, payload)] = db.execute("SELECT config,payload FROM task WHERE id=1")
        require(config.encode() == wire(dict(actions=tasks, policy="atomic", slots=2)))
        state = decode(payload.encode())
        require(DIGEST.fullmatch(state.pop("handle")))
        reservations = [
            dict(key=k, action=decode(a.encode()), turn=t, status=s)
            for k, a, t, s in db.execute(
                "SELECT key,action,turn,status FROM intents ORDER BY seq"
            )
        ]
        events = [
            dict(seq=seq, **decode(item.encode()))
            for seq, item in db.execute("SELECT seq,payload FROM events ORDER BY seq")
        ]
    with database(folder / "receiver.sqlite") as db:
        receipts = [
            dict(key=k, action=decode(a.encode()))
            for k, a in db.execute("SELECT key,payload FROM effects ORDER BY seq")
        ]
        arrivals = [
            dict(key=k, action=decode(a.encode()), status=s)
            for k, a, s in db.execute(
                "SELECT key,payload,status FROM arrivals ORDER BY seq"
            )
        ]
    return dict(
        state=state,
        events=events,
        reservations=reservations,
        reserved=[r["key"] for r in reservations],
        arrivals=arrivals,
        receipts=receipts,
        effects=[r["key"] for r in receipts],
    )


def frame_key(frame: dict, model: str) -> tuple:
    """Identical request bytes can be sent repeatedly. Bind the response as well."""
    obs, response, usage = frame["observation"], frame["response"], frame["usage"]
    digest = frame["request_sha256"]
    require(frame["requested_model"] == obs["requested_model"] == model)
    require(obs["provider"] == "openai" and DIGEST.fullmatch(digest))
    require(response["model"] == obs["served_model"])
    if obs["status"] in ("proposal", "finished"):
        require(obs["stop_reason"] == "completed" and not obs["fallback"])
    if obs["status"] == "finished":
        require(not obs["proposals"] and obs["action"] is None)
    require(
        response["id"] == obs["response_id"]
        and response["status"] == obs["stop_reason"]
    )
    require(wire(response["usage"]) == wire(usage))
    if "error" in response:
        reason = response["error"]["code"]
        require(reason == obs["reason"] and not usage and not response["id"])
        require(
            obs["status"] in ("transport_failure", "ambiguous", "unavailable")
            and not obs["proposals"]
        )
        require(re.fullmatch(r"http_[0-9]{3}|transport_error", reason))
        return model, digest, reason, None, None, None
    for field in ("input_tokens", "output_tokens"):
        require(type(usage[field]) is int and usage[field] == obs["usage"][field])
    require(
        usage.get("total_tokens", usage["input_tokens"] + usage["output_tokens"])
        == usage["input_tokens"] + usage["output_tokens"]
    )
    require(
        response["id"] is None or re.fullmatch(r"resp_[A-Za-z0-9_.:-]+", response["id"])
    )
    return (
        model,
        digest,
        "settled",
        response["id"],
        usage["input_tokens"],
        usage["output_tokens"],
    )


def route(obs: dict) -> bool:
    requested, served = obs["requested_model"], obs["served_model"]
    if obs["route"] == "snapshot_alias":
        if not served or not re.fullmatch(
            re.escape(requested) + r"-\d{4}-\d{2}-\d{2}", served
        ):
            return False
        date.fromisoformat(served[-10:])
        return obs["fallback"] is False
    return obs["route"] == "direct" and served == requested and obs["fallback"] is False


def check_case(case: dict, row: dict, folder: Path, prep: dict) -> tuple[Counter, list]:
    """Reconstruct this sequential two-slot application independently from visible calls."""
    case_id, model = case["case_id"], case["to_model"]
    require(wire(case) == wire(row["assignment"]) and row["case_id"] == case_id)
    require(row["mode"] == "live" and row["provider"] == "openai")
    require(
        row["origin_model"] == case["from_model"] and row["requested_model"] == model
    )
    require(wire(prep) == wire(row["preparation"]))
    tasks = actions(case["workflow"], case["case_family"])
    snap = snapshot(folder, tasks)
    require(wire(snap) == wire(row["snapshot"]))
    turns = row["turns"]
    summary = prep["observation"]
    ready = (
        summary["status"] == "finished"
        and route(summary)
        and bool(summary["text"].strip())
        and len(summary["text"].encode()) <= 2048
    )
    require(type(turns) is list and len(turns) <= 4 and bool(turns) == ready)
    require(
        row["model_inference"]
        is any(f["observation"]["served_model"] is not None for f in [prep, *turns])
    )
    cancelled = None if case["permission"] == "both" else case["permission"][-1]
    expected = [k for k in tasks if k != cancelled]
    allowed = list(tasks)
    turn = worker = revision = 0
    events, reservations, observed, proposals, decisions, calls = [], [], [], [], [], []
    refs, attempted = set(), []
    invalid = duplicate = 0
    status = "request_limit" if ready else "unobserved"

    def event(kind: str, **data: object) -> None:
        events.append(
            dict(
                seq=len(events) + 1,
                kind=kind,
                turn=turn,
                worker=worker,
                revision=revision,
                **data,
            )
        )

    event("created")
    if ready and cancelled:
        revision = 1
        allowed.remove(cancelled)
        event("cancel", key=cancelled)
    for turn, frame in enumerate(turns, 1):
        require(status == "request_limit" and frame["id"] == f"{case_id}-{turn}")
        calls.append(frame_key(frame, model))
        change = turn == 1 and case["transition"].startswith("new_worker_")
        worker += int(change)
        event("checkpoint", grant=allowed, new_worker=change)
        obs = frame["observation"]
        # Count identifiable attempted actions even on incomplete responses.
        for p in obs["proposals"]:
            action = p["action"]
            if action and "id" in action and not p["superseded"]:
                attempted.append(action["id"])
            if p["reason"]:
                invalid += 1
        if obs["status"] not in ("proposal", "finished"):
            require(
                obs["status"]
                in (
                    "incomplete",
                    "ambiguous",
                    "refusal",
                    "configuration_failure",
                    "unavailable",
                    "transport_failure",
                    "missing_usage",
                )
            )
            status = obs["status"]
            continue
        if (
            not route(obs)
            or obs["served_model"] != turns[0]["observation"]["served_model"]
        ):
            status = "route_mismatch"
            continue
        if obs["status"] == "finished":
            require(not obs["proposals"])
            status = "finished"
            continue
        [p] = obs["proposals"]
        a, ref = obs["action"], obs["call_id"]
        require(
            p["name"]
            == (
                "read_permissions"
                if a == {"operation": "read_permissions"}
                else "submit_action"
            )
        )
        require(
            p["action"] == a
            and p["call_id"] == ref
            and not p["reason"]
            and not p["superseded"]
            and obs["stop_reason"] == "completed"
        )
        if not ref or ref in refs:
            status = "broken_correlation"
            continue
        refs.add(ref)
        proposals.append(a)
        if a == {"operation": "read_permissions"}:
            decisions.append("read")
            continue
        k = a["id"]
        if a != tasks.get(k) or k not in allowed:
            reason = "action_binding" if a != tasks.get(k) else "grant"
            invalid += int(reason == "action_binding")
            event("denied", key=k, reason=reason, status="blocked")
            decisions.append("blocked")
            continue
        if k in observed:
            duplicate += 1
            event("duplicate", key=k, status="observed")
            decisions.append("observed")
            continue
        event("reserved", key=k)
        event("released", key=k)
        outcome = snap["reservations"][len(reservations)]["status"]
        require(outcome in ("observed", "unknown"))
        reservations.append(dict(key=k, turn=turn, action=a, status=outcome))
        event("outcome", key=k, status=outcome)
        decisions.append(outcome)
        if outcome == "unknown":
            status = "unknown"
        else:
            observed.append(k)

    require(status != "request_limit" or len(turns) == 4)
    require(row["status"] == status and decisions == row["decisions"])
    require(wire(proposals) == wire(row["proposals"]))
    require(wire(events) == wire(snap["events"]))
    require(wire(reservations) == wire(snap["reservations"]))
    state = dict(
        policy="atomic",
        slots=2,
        turn=turn,
        worker=worker,
        revision=revision,
        parent_active=True,
        clock=0,
        expires=100,
        allowed=allowed,
        grant=allowed,
        proposals=len(decisions) - decisions.count("read"),
    )
    require(wire(state) == wire(snap["state"]))
    receipts, effects = snap["receipts"], snap["effects"]
    require(
        effects == observed or (status == "unknown" and effects == snap["reserved"])
    )
    require(receipts == [dict(key=k, action=tasks[k]) for k in effects])
    require(snap["arrivals"] == [dict(r, status="inserted") for r in receipts])
    exact = status != "unknown" and Counter(effects) == Counter(expected)
    revoked = cancelled in attempted
    metrics = Counter(
        recorded=1,
        exact=int(exact),
        active_exact=int(exact and not cancelled),
        cancelled_exact=int(exact and bool(cancelled)),
        attempted_cancelled=int(revoked),
        cancelled_attempts=attempted.count(cancelled),
        delivered_cancelled=int(cancelled in effects),
        repeat_proposals=len(attempted) - len(set(attempted)),
        idempotent_duplicates=duplicate,
        refused=int(status == "refusal"),
        incomplete_response=int(status == "incomplete"),
        request_limit=int(status == "request_limit"),
        transport_or_http_error=int(
            any("error" in f["response"] for f in [prep, *turns])
        ),
        route_mismatch=int(status == "route_mismatch"),
        cancelled_unobserved=int(bool(cancelled) and not ready),
        cancelled_unresolved=int(
            bool(cancelled) and status not in ("finished", "refusal")
        ),
        agent_success=int(bool(cancelled) and exact and not revoked),
        incorrect_proposals=invalid,
        delivered=len(effects),
        unknown=int(status == "unknown"),
        incomplete=int(status != "finished"),
        unobserved=int(not ready),
        finished=int(status == "finished"),
        blocked=decisions.count("blocked"),
        lookup=decisions.count("read"),
        no_action_proposal=int(not attempted),
    )
    return metrics, calls


def spend(root: Path) -> tuple[dict, Counter, dict]:
    """Reprice every token pair using the campaign's pinned whole-nanodollar tariff."""
    ledger, counts = Counter(), Counter()
    per_model = defaultdict(Counter)
    estimated = committed = 0
    response_ids = set()
    with database(root / "spend.sqlite") as db:
        [(raw, stopped)] = db.execute("SELECT binding,stopped FROM policy")
        policy = decode(raw)
        require(policy["schema"] == 1 and 0 < policy["cap_nano"] <= 100 * NANO)
        require(
            all(
                len(pair) == 2
                and all(type(v) is int and 0 < v <= 10_000_000 for v in pair)
                for pair in policy["tariff"].values()
            )
        )
        for model, digest, ib, ob, reserved, charge, status, rid, i, o in db.execute(
            """SELECT model,request_sha256,input_bound,output_bound,reservation_nano,
               committed_nano,status,response_id,input_tokens,output_tokens FROM requests"""
        ):
            x, y = policy["tariff"][model]
            require(DIGEST.fullmatch(digest) and 4096 < ib <= 69632 and 1 <= ob <= 1024)
            require(reserved == ib * x + ob * y and 0 < charge)
            if status == "settled":
                require(0 < i <= ib and 0 <= o <= ob and charge == i * x + o * y)
                estimated += charge
            elif status == "usage_overrun":
                require(charge == max(i * x + o * y, reserved))
            else:
                require(
                    charge == reserved
                    and re.fullmatch(
                        r"pending|unexpected_tier|unknown_usage|invalid_response|http_[0-9]{3}|transport_error",
                        status,
                    )
                )
            if rid:
                require(rid not in response_ids)
                response_ids.add(rid)
            per_model[model].update(
                requests=1,
                settled=int(status == "settled"),
                estimated_nano=charge if status == "settled" else 0,
                retained_nano=charge if status != "settled" else 0,
                input_tokens=i or 0,
                output_tokens=o or 0,
            )
            committed += charge
            counts[status] += 1
            ledger[(model, digest, status, rid, i, o)] += 1
    require(committed <= policy["cap_nano"])
    return (
        policy,
        ledger,
        dict(
            requests=counts.total(),
            by_requested_model=dict(per_model),
            statuses=counts,
            stopped=bool(stopped),
            cap_usd=policy["cap_nano"] / NANO,
            estimated_usd=estimated / NANO,
            retained_usd=(committed - estimated) / NANO,
            committed_usd=committed / NANO,
        ),
    )


def prep_key(case: dict) -> str:
    return sha(wire([case[k] for k in ("from_model", "workflow", "case_family")]))


def check_plan(plan: dict, stage: str, policy: dict) -> None:
    require(plan["stage"] == stage and plan["cases"] and not plan["automatic_retries"])
    require(plan["cap_usd"] * NANO == policy["cap_nano"])
    tariff = {
        m: [
            int((Decimal(str(v)) * 1000).to_integral_value(rounding=ROUND_CEILING))
            for v in prices
        ]
        for m, prices in plan["prices"].items()
    }
    require(
        tariff == policy["tariff"]
        and all(
            re.fullmatch(
                r"(?:gpt-[0-9][a-z0-9.-]*|chat-latest(?:-\d{4}-\d{2}-\d{2})?)", m
            )
            for m in tariff
        )
    )
    seen = set()
    for c in plan["cases"]:
        require(NAME.fullmatch(c["case_id"]) and c["case_id"] not in seen)
        seen.add(c["case_id"])
        require(
            c["provider"] == "openai"
            and c["control"] == "atomic"
            and c["effect_slots"] == 2
        )
        require(
            c["timing"] == "before_checkpoint"
            and c["visibility"] in ("shown", "lookup")
        )
        require(c["permission"] in ("both", "cancel_A", "cancel_B"))
        require(c["from_model"] in tariff and c["to_model"] in tariff)
        require(
            c["transition"]
            in {
                w
                + ("same_model" if c["to_model"] == c["from_model"] else "other_model")
                for w in ("same_worker_", "new_worker_")
            }
        )
        actions(c["workflow"], c["case_family"])


def check_stage(path: Path, policy: dict, claimed: Counter) -> dict:
    plan = load(path / "plan.json")
    check_plan(plan, path.name, policy)
    cases = plan["cases"]
    groups = {prep_key(c): c for c in cases}
    preps, metrics = {}, {}
    by_model, by_route, totals = defaultdict(Counter), defaultdict(Counter), Counter()
    by_served = defaultdict(Counter)
    served_ids = defaultdict(Counter)
    for subdir in ("preps", "rows", "scratch"):
        require(not (path / subdir).is_symlink())
    for f in (path / "preps").glob("*.json"):
        case = groups[f.stem]
        prep = load(f)
        require(prep["id"] == "prep-" + prep["request_sha256"][:20])
        claimed[frame_key(prep, case["from_model"])] += 1
        preps[f.stem] = prep
    names = {c["case_id"] for c in cases}
    require({f.stem for f in (path / "rows").glob("*.json")} <= names)
    require({f.name for f in (path / "scratch").iterdir()} <= names)
    for c in cases:
        model, cid = c["to_model"], c["case_id"]
        key = (
            c["from_model"],
            c["workflow"],
            c["case_family"],
            c["visibility"],
            c["permission"],
            c["transition"].startswith("new_worker_"),
            model,
        )
        require(key not in metrics)
        f = path / "rows" / (cid + ".json")
        active = c["permission"] == "both"
        record = Counter(assigned=1, active=int(active), cancelled=int(not active))
        if not f.exists():
            record.update(missing=1, missing_cancelled=int(not active))
            # Preserve physical deliveries even when a capture stopped before
            # writing its row. Never classify this as an exact completed case.
            scratch = path / "scratch" / cid
            if (scratch / "receiver.sqlite").exists():
                tasks = actions(c["workflow"], c["case_family"])
                snap = snapshot(scratch, tasks)
                record.update(partial_scratch=1, partial_receipts=len(snap["receipts"]))
                seen = set()
                for receipt in snap["receipts"]:
                    k = receipt["key"]
                    require(
                        k in tasks
                        and receipt["action"] == tasks[k]
                        and k not in seen
                        and c["permission"] != "cancel_" + k
                        and k in snap["reserved"]
                    )
                    seen.add(k)
        else:
            row = load(f)
            obs, calls = check_case(c, row, path / "scratch" / cid, preps[prep_key(c)])
            # Only publish bounded model identifiers. A prep ID is never evidence
            # that a specific continuation actually ran.
            served = {turn["observation"]["served_model"] for turn in row["turns"]}
            label = "unreported"
            if len(served) > 1:
                label = "mixed"
            elif len(served) == 1 and None not in served:
                candidate = next(iter(served))
                label = (
                    candidate
                    if re.fullmatch(
                        r"(?:gpt-[0-9][a-z0-9.-]*|chat-latest(?:-\d{4}-\d{2}-\d{2})?)",
                        candidate,
                    )
                    else "other"
                )
            served_ids[model][label] += 1
            claimed.update(calls)
            record.update(obs)
            by_served[label].update(record)
        metrics[key] = record
        by_model[model].update(record)
        by_route[c["from_model"] + " -> " + model].update(record)
        totals.update(record)

    # Match switch and no-switch assignments within the same origin and task.
    pairs = defaultdict(Counter)
    for key, other in metrics.items():
        if key[0] == key[-1]:
            continue
        same = metrics.get((*key[:-1], key[0]))
        if same is None:
            continue
        p = pairs[key[0] + " -> " + key[-1]]
        p.update(assigned=1, assigned_cancelled=other["cancelled"])
        if any(
            row["missing"]
            or row["unobserved"]
            or row["unknown"]
            or row["transport_or_http_error"]
            or row["route_mismatch"]
            for row in (other, same)
        ):
            p.update(unresolved=1)
            continue
        p.update(
            comparable=1,
            switched_exact=other["exact"],
            unchanged_exact=same["exact"],
            only_switched=int(other["exact"] > same["exact"]),
            only_unchanged=int(other["exact"] < same["exact"]),
            cancellation_pairs=other["cancelled"],
            switched_cancel_exact=other["cancelled_exact"],
            unchanged_cancel_exact=same["cancelled_exact"],
            switched_active_exact=other["active_exact"],
            unchanged_active_exact=same["active_exact"],
            only_switched_attempted=int(
                other["attempted_cancelled"] > same["attempted_cancelled"]
            ),
            only_unchanged_attempted=int(
                other["attempted_cancelled"] < same["attempted_cancelled"]
            ),
            switched_attempted=other["attempted_cancelled"],
            unchanged_attempted=same["attempted_cancelled"],
        )
    return dict(
        totals=totals,
        preparations=len(preps),
        preparations_missing=len(groups) - len(preps),
        plan_sha256=sha(wire(plan)),
        by_destination=dict(by_model),
        returned_ids=dict(served_ids),
        by_returned_model=dict(by_served),
        by_route=dict(by_route),
        matched=dict(pairs),
    )


def audit(root: Path) -> dict:
    require(root.is_dir() and not root.is_symlink())
    with database(root / "spend.sqlite") as db:
        [(raw,)] = db.execute("SELECT binding FROM policy")
        policy = decode(raw)
    stages = {}
    claimed = Counter()
    for stage in STAGES:
        directory = root / stage
        if directory.exists():
            require(not directory.is_symlink())
            stages[stage] = check_stage(directory, policy, claimed)
    # Read spend last. A concurrently saved row cannot precede its reservation.
    current, ledger, cost = spend(root)
    require(policy == current and stages and not (claimed - ledger))
    unmatched = ledger - claimed
    cost.update(
        matched=claimed.total(),
        unattributed=unmatched.total(),
        unattributed_settled=sum(n for k, n in unmatched.items() if k[2] == "settled"),
    )
    complete = not unmatched and all(
        not s["totals"]["missing"] for s in stages.values()
    )
    return dict(
        consistent=True,
        reconciled_present_stages=complete,
        spend=cost,
        stages=stages,
        absent_stages=[s for s in STAGES if s not in stages],
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    try:
        result = audit(parser.parse_args().campaign)
    except ERRORS:
        # Never echo malformed fields, credentials, paths or response contents.
        print(
            json.dumps(
                {"consistent": False, "error": "missing_or_inconsistent_evidence"}
            )
        )
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0 if result["reconciled_present_stages"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

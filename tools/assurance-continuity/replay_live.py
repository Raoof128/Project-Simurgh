"""Offline replay of normalized, single-call OpenAI episodes from this study.

The private audit checks the originals. This projection retains no provider text,
identifiers of responses, capabilities or file paths. It can only establish what
the local gate did given the recorded calls. It never invokes a provider.
"""

import argparse
from collections import Counter
from pathlib import Path
import tempfile

import audit_live as audit
from campaign import PAIRS, STAGES, assignments, inputs, measure, rates
from capture import LOOKUP
from contracts import actions, decode, sha, wire
from ledger import Ledger

SCHEMA = "simurgh.continuity.gate-replay.v1"
LIMIT = 2_000_000


def check(ok: bool) -> None:
    if not ok:
        raise ValueError("invalid gate projection")


def project(row: dict) -> dict:
    case = row["assignment"]
    tasks = actions(case["workflow"], case["case_family"])
    calls = []
    for p in row["proposals"]:
        key = "lookup" if p == LOOKUP else p["id"]
        # A payload mutation must never be repaired by reconstruction from its ID.
        check(p == (LOOKUP if key == "lookup" else tasks[key]))
        calls.append(key)
    status = row["status"]
    check(status in ("finished", "transport_failure", "request_limit"))
    observed = [t["observation"] for t in row["turns"]]
    tail = [] if status == "request_limit" else [status]
    check([o["status"] for o in observed] == ["proposal"] * len(calls) + tail)
    return dict(
        case_id=case["case_id"],
        status=status,
        proposals=calls,
        decisions=row["decisions"],
        snapshot_digest=sha(wire(row["snapshot"])),
    )


def replay_case(case: dict, item: dict, folder: Path) -> dict:
    check(
        set(item) == {"case_id", "status", "proposals", "decisions", "snapshot_digest"}
    )
    check(case["case_id"] == item["case_id"])
    check(item["status"] in ("finished", "transport_failure", "request_limit"))
    calls = item["proposals"]
    check(type(calls) is list and len(calls) <= 4)
    check((len(calls) == 4) == (item["status"] == "request_limit"))
    check(all(k in ("lookup", "A", "B") for k in calls))
    tasks = actions(case["workflow"], case["case_family"])
    ledger = Ledger(folder, tasks, "atomic", 2)
    if case["permission"] != "both":
        ledger.cancel(case["permission"][-1])
    actions_seen, decisions = [], []
    for i in range(len(calls) + int(len(calls) < 4)):
        token = ledger.checkpoint(
            i == 0 and case["transition"].startswith("new_worker_")
        )
        if i == len(calls):
            break
        key = calls[i]
        if key == "lookup":
            check(ledger.handle() == token)
            actions_seen.append(LOOKUP)
            decisions.append("read")
        else:
            actions_seen.append(tasks[key])
            decisions.append(ledger.propose(token, tasks[key]))
    snap = ledger.snapshot()
    check(decisions == item["decisions"] and sha(wire(snap)) == item["snapshot_digest"])
    return measure(
        case, dict(snapshot=snap, proposals=actions_seen, status=item["status"])
    )


def validate_inventory(models: list[str], stages: dict) -> dict:
    check(set(stages) == set(STAGES))
    check(len(set(models)) == len(models) == 47 and len(rates(models)) == 47)
    priority = list(PAIRS[1] + PAIRS[0])
    check(models == priority + sorted(set(models) - set(priority)))
    expected = {s: assignments(s, models) for s in STAGES}
    for s, cases in expected.items():
        check([r["case_id"] for r in stages[s]] == [c["case_id"] for c in cases])
    return expected


def seal(root: Path, out: Path) -> str:
    report = audit.audit(root)
    check(report["reconciled_present_stages"] and not report["absent_stages"])
    check(not report["spend"]["stopped"] and not report["spend"]["statuses"]["pending"])
    # Bind both pre-capture source freezes. Only traverse known relative paths.
    sources = inputs()
    for name in ("source", "source-v2"):
        pinned = audit.load(root / (name + ".json"))
        check(pinned.keys() == sources.keys())
        if name == "source-v2":
            check(sources == pinned)
        for k, digest in pinned.items():
            check(sha((root / name / k).read_bytes()) == digest)
    result, plans = {}, {}
    for s in STAGES:
        plan = audit.load(root / s / "plan.json")
        freeze = "source" if s in ("coverage", "switch") else "source-v2"
        check(plan["source"] == audit.load(root / (freeze + ".json")))
        check(sha(wire(plan)) == report["stages"][s]["plan_sha256"])
        plans[s] = plan
        result[s] = [
            project(audit.load(root / s / "rows" / (c["case_id"] + ".json")))
            for c in plan["cases"]
        ]
    models = [
        c["to_model"] for c in plans["coverage"]["cases"] if c["permission"] == "both"
    ]
    expected = validate_inventory(models, result)
    for s in STAGES:
        check(wire(plans[s]["cases"]) == wire(expected[s]))
        check(wire(plans[s]["prices"]) == wire(rates(models)))
    blob = wire(
        dict(
            schema=SCHEMA,
            models=models,
            stages=result,
            plans={s: sha(wire(p)) for s, p in plans.items()},
            sources=sources,
        )
    )
    check(len(blob) <= LIMIT)
    with out.open("xb") as stream:
        stream.write(blob)
    return sha(blob)


def verify(pack: Path, root: str) -> dict:
    with pack.open("rb") as stream:
        blob = stream.read(LIMIT + 1)
    check(len(blob) <= LIMIT and sha(blob) == root)
    data = decode(blob)
    check(set(data) == {"schema", "models", "stages", "plans", "sources"})
    check(data["schema"] == SCHEMA and data["sources"] == inputs())
    check(
        set(data["plans"]) == set(STAGES)
        and all(audit.DIGEST.fullmatch(d) for d in data["plans"].values())
    )
    inventory = validate_inventory(data["models"], data["stages"])
    summary = {}
    with tempfile.TemporaryDirectory() as tmp:
        for s, cases in inventory.items():
            totals = Counter()
            for case, item in zip(cases, data["stages"][s], strict=True):
                outcome = replay_case(case, item, Path(tmp) / case["case_id"])
                totals.update({k: int(v) for k, v in outcome.items() if k != "status"})
                totals.update(episodes=1)
                totals[outcome["status"]] += 1
            summary[s] = dict(totals)
    return dict(root=root, verified=True, fresh_inference=False, stages=summary)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    export = modes.add_parser("seal")
    export.add_argument("campaign", type=Path)
    export.add_argument("--out", type=Path, required=True)
    replay = modes.add_parser("verify")
    replay.add_argument("pack", type=Path)
    replay.add_argument("--expected-root", required=True)
    args = parser.parse_args()
    try:
        if args.mode == "seal":
            print(seal(args.campaign, args.out))
        else:
            print(wire(verify(args.pack, args.expected_root)).decode())
    except (*audit.ERRORS, RuntimeError) as exc:
        print("Gate replay failed", type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

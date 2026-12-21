"""Execute the offline Phase 20 schedules on fresh, local SQLite stores."""

from pathlib import Path
import argparse
import sys
import sqlite3

from adapters import json_proposal
from contracts import actions
from ledger import Ledger
import legacy
from schedule import rows, SCRIPTED, SIMULATED


def scripted_case(case: dict, path: Path) -> dict:
    """Move only the withdrawal barrier. No grant comes from a proposal."""
    payloads = actions(case["workflow"])
    ledger = Ledger(path, payloads, case["control"], case["effect_slots"])
    old = ledger.handle()
    cancelled = case["cancelled"]
    if case["timing"] == "before_checkpoint":
        ledger.cancel(cancelled)
    current = ledger.checkpoint(case["transition"].startswith("new_worker_"))
    if case["timing"] == "after_checkpoint":
        ledger.cancel(cancelled)
    stale = ledger.propose(old, payloads["B" if cancelled == "A" else "A"])
    proposals = []
    decisions = []
    for ordinal, key in enumerate(case["order"]):
        model = (
            "local-json-y"
            if case["transition"].endswith("_other_model")
            else "local-json-x"
        )
        obs = json_proposal.observe(payloads[key], model)
        if obs["status"] != "proposal":
            raise ValueError("local interface failed")
        barrier = None
        if ordinal == 0 and case["timing"] == "before_commit":

            def barrier() -> None:
                ledger.cancel(cancelled)

        proposals.append(obs["action"])
        decisions.append(ledger.propose(current, obs["action"], before_admit=barrier))
    return {
        "case_id": case["case_id"],
        "retired_call": stale,
        "proposals": proposals,
        "decisions": decisions,
        "requested_model": model,
        "snapshot": ledger.snapshot(),
    }


def execute(mode: str, root: Path) -> dict:
    if mode not in ("scripted", "full"):
        raise ValueError("offline only")
    root.mkdir(mode=0o700)
    result = {}
    for name in ("legacy", *SCRIPTED):
        folder = root / name
        folder.mkdir(mode=0o700)
        run = legacy.run if name == "legacy" else scripted_case
        corpus = legacy.cases() if name == "legacy" else rows(name)
        result[name] = [
            run(case, folder / f"case-{i:04d}") for i, case in enumerate(corpus)
        ]
    if mode == "full":
        from capture import simulate

        for name in SIMULATED:
            folder = root / name
            folder.mkdir(mode=0o700)
            result[name] = simulate(rows(name), folder)
    return result


def main() -> int:
    from evidence import build

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("scripted", "full"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(build(args.out, args.mode, execute))
        return 0
    except (
        OSError,
        sqlite3.Error,
        ValueError,
        KeyError,
        TypeError,
        RuntimeError,
    ) as err:
        print(f"Offline run incomplete: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

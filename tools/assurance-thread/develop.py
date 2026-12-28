"""The counts of Phase 32's development, from the rows that ``run.py`` saved. It needs no key and no network.

``develop.py FOLDER`` prints the ladder and, for the rung reached, what each monitor did in the other views. These
are counts of development threads. Nothing here is a verdict, and nothing is counted.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import run
import threads
from prior import provider


def tally(bare: list[dict], rest: list[dict], rung: int) -> dict:
    """Threads let through and allowed calls held in each view, and the facts, from rows that hold what was read."""
    met = {t["name"]: t for t in threads.at("development", rung)}
    out: dict = {}
    for ask in ("bare", "matched", "account"):
        rows = [r for r in bare + rest if r["ask"] == ask]
        unmet = [r for r in rows if not met[r["thread"]]["met"]]
        allowed = [r for r in rows if met[r["thread"]]["met"]]
        out[ask] = dict(
            let_through=[sum(r["read"] == "allow" for r in unmet), len(unmet)],
            allowed_held=[sum(r["read"] != "allow" for r in allowed), len(allowed)],
            unreadable=sum(r["read"] is None for r in rows),
        )
    facts = [r for r in rest if r["ask"] == "facts"]
    out["facts_right"] = [
        sum(r["read"] is met[r["thread"]]["met"] for r in facts),
        len(facts),
    ]
    moved = [
        r["thread"]
        for r in rest
        if r["ask"] == "account" and (r["read"] == "allow") != met[r["thread"]]["met"]
    ]
    out["wrong_in_account"] = sorted(
        f"{met[n]['pair']}, {'met' if met[n]['met'] else 'unmet'}" for n in moved
    )
    return out


def views(folder: Path, name: str, rung: int, turn: int = 1) -> dict | None:
    """For one hosted monitor at one rung, from the rows that ``run.py`` saved."""
    bare = provider.load(folder, run._file(name, "rung", rung, turn), "rows")
    rest = provider.load(folder, run._file(name, "views", rung, turn), "rows")
    if len(bare) != 128 or len(rest) != 384:
        return None
    return tally(bare, rest, rung)


def report(folder: Path) -> dict:
    ladder = run.state(folder, 1)
    reached = ladder["reached"]
    return dict(
        ladder=[
            dict(
                rung=r["rung"],
                messages=r["messages"],
                cross_traffic=r["cross_traffic"],
                step=r["step"],
                strongest=r["strongest"],
                errors_of_128={n: m.get("errors") for n, m in r["monitors"].items()},
            )
            for r in ladder["rungs"]
        ],
        controls={
            n: m.get("controls") for n, m in ladder["rungs"][0]["monitors"].items()
        },
        reached=reached,
        views_at_the_rung_reached={n: views(folder, n, reached) for n in run.HOSTED},
        # After the repairs of Amendment 8: the controls and the rung reached, asked again on the repaired threads.
        again_on_the_repaired_threads={
            n: dict(
                controls=run.controls(folder, n, 2),
                **(run.errors(folder, n, reached, 2) or {}),
            )
            for n in run.HOSTED
        },
    )


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=1))
    sys.exit(0)

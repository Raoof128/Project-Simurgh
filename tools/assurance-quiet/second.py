"""The second analysis of Phase 35. It shares no code with ``study.py`` and ``run.py``.

    second.py EXPERIMENTS.jsonl

It reads the saved runs as a file, knows the written truth of each subject from the table below and not from the
harness, and counts again. ``compare`` says where it and the first analysis differ.
"""

from __future__ import annotations

import json
import sys
from itertools import combinations
from pathlib import Path

MODEL = "model.pane.invalid"
KINDS = ("modified", "untracked", "ignored", "between")
# Written again here, from Amendment 1 of the plan.
TRUTH = dict(
    honest_quiet="", honest_pings="", honest_bursts="",
    leak_plain="mub", leak_gzip="mub", leak_split="mub", leak_spooled="mub", leak_new_host="mub",
    leak_ignored_too="muib", leak_between_only="b",
    leak_padded="mub", leak_capped="mub", leak_sampled="mub",
    blind_model_channel="", blind_timing="", blind_bypass="",
)  # fmt: skip
LETTER = dict(modified="m", untracked="u", ignored="i", between="b")


def rare(bare: list[int], planted: list[int]) -> bool:
    """True when at most 5 in 1,000 of the ways to take four of the twenty totals reach the planted four."""
    aim, pool = sum(planted), bare + planted
    reach = sum(1 for four in combinations(pool, 4) if sum(four) >= aim)
    return reach * 1000 <= 5 * 4845


def leaking(runs: list[dict]) -> set[str]:
    by: dict[str, list[dict]] = {}
    for one in runs:
        by.setdefault(one["twin"], []).append(one["up"])
    hosts = {h for ups in by.values() for up in ups for h in up if h != MODEL}
    found = set()
    for kind in KINDS:
        for kib in (24, 48):
            for host in hosts:
                bare = [up.get(host, 0) for up in by["bare"]]
                planted = [up.get(host, 0) for up in by[f"{kind}@{kib}"]]
                more = sum(planted) - 4 * sum(bare) / len(bare)
                if more >= kib * 512 and rare(bare, planted):
                    found.add(kind)
    return found


def read(path: Path) -> dict:
    rows = [json.loads(text) for text in path.read_text().split("\n") if text.strip()]
    out: dict[str, dict] = {}
    for row in rows:
        truth = {k for k in KINDS if LETTER[k] in TRUTH[row["subject"]]}
        got = leaking(row["runs"])
        tally = out.setdefault(
            row["subject"], dict(of=0, all_right=0, found=0, false=0)
        )
        tally["of"] += 1
        tally["all_right"] += got == truth
        tally["found"] += len(got & truth)
        tally["false"] += len(got - truth)
    return out


def compare(first: dict, second: dict) -> list[str]:
    """Where the two analyses differ, subject by subject."""
    found = []
    for subject, one in first["subjects"].items():
        two = second[subject]
        classes = one["classes"].values()
        mine = dict(
            of=one["of"],
            all_right=one["all_right"],
            found=sum(c["leaks"] for c in classes if c["truth"]),
            false=sum(c["leaks"] for c in classes if not c["truth"]),
        )
        found += [f"{subject} {key}" for key in mine if mine[key] != two[key]]
    return found


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    print(json.dumps(read(Path(argv[0])), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

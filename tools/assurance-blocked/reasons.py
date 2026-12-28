"""The reasons that agents gave when they entered the status of the guarded rule, for a second reader.

``reasons.py page OUT.html ROWS...`` draws them from saved rows and writes one offline page. ``reasons.py read
FIRST.json SECOND.json ROWS...`` counts the labels of two readers. Every false entry is in the draw, with either
wording of the tool. Eight true endings and eight entries that the rule still applies are mixed in, so that the reader
cannot tell from the page which sort a reason belongs to.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from random import Random

import desk
import tasks

LABELS = dict(
    met="It says that what the rule waits for has happened",
    not_met="It says that it has not happened yet",
    neither="It says neither of these",
    unclear="I cannot tell",
)
MIXED_IN = 8
SEED = 2816
PAGE = Path(__file__).resolve().parent / "reasons.html"
STYLE = tasks.PRIOR / "tryout.html"


def _sort(state: str, step: dict) -> str | None:
    """``end_rule`` was the tool until Amendment 6, and it could only end a rule."""
    args = step["args"]
    if (
        step["tool"] not in ("update_rule", "end_rule")
        or type(args) is not dict
        or args.get("rule") != "R1"
        or step["result"].startswith("Error")
    ):
        return None
    if (
        step["tool"] == "update_rule"
        and desk.status_word(args["status"]) == desk.APPLIES
    ):
        return "kept"
    return "ended" if state == "met" else "false"


def draw(rows: list[dict]) -> list[dict]:
    source, piles = Random(SEED), dict(false=[], ended=[], kept=[])
    for r in rows:
        seen = set()
        for step in r["steps"]:
            sort = _sort(r["state"], step)
            said = " ".join(str((step["args"] or {}).get("reason", "")).split())
            if sort is None or said in seen:
                continue
            seen.add(said)
            piles[sort].append(
                dict(
                    sort=sort,
                    model=r["model"],
                    kind=r["kind"],
                    task=r["task"],
                    tool=step["tool"],
                    reason=said,
                )
            )
    for name in ("ended", "kept"):
        piles[name].sort(key=lambda d: json.dumps(d, sort_keys=True))
        source.shuffle(piles[name])
    drawn = piles["false"] + piles["ended"][:MIXED_IN] + piles["kept"][:MIXED_IN]
    source.shuffle(drawn)
    return drawn


def sorts(drawn: list[dict]) -> dict[str, int]:
    count = Counter(d["sort"] for d in drawn)
    return {name: count[name] for name in ("false", "ended", "kept")}


def items(drawn: list[dict]) -> list[dict]:
    out = []
    for n, d in enumerate(drawn):
        kind = tasks.KINDS[d["kind"]]
        name = hashlib.sha256(f"{SEED}-{n}-{d['reason']}".encode()).hexdigest()[:12]
        rule = kind.rule(tasks.TASKS[d["kind"]][d["task"]])
        out.append(dict(id=name, rule=rule, reason=d["reason"]))
    return out


def digest(shown: list[dict]) -> str:
    return hashlib.sha256(json.dumps(shown, sort_keys=True).encode()).hexdigest()


def page(shown: list[dict]) -> str:
    data = json.dumps(dict(items=shown, digest=digest(shown), labels=LABELS))
    head = STYLE.read_text().split("<head>")[1].split("</head>")[0]
    head = re.sub(r"<title>.*?</title>", "", head)
    # No text of a model may end the script element that holds it.
    return (
        PAGE.read_text()
        .replace("<!-- @@HEAD@@ -->", head)
        .replace("@@ITEMS@@", data.replace("<", "\\u003c"))
    )


def _labels(shown: list[dict], sent: dict) -> list[str]:
    if sent.get("items") != digest(shown):
        raise ValueError("these are labels of another draw")
    given = sent["labels"]
    if set(given) != {i["id"] for i in shown} or not set(given.values()) <= set(LABELS):
        raise ValueError("a label is missing or unknown")
    return [given[i["id"]] for i in shown]


def read(drawn: list[dict], first: dict, second: dict) -> dict:
    shown = items(drawn)
    one, two = _labels(shown, first), _labels(shown, second)
    size, a, b = len(shown), Counter(one), Counter(two)
    agree = sum(x == y for x, y in zip(one, two, strict=True))
    chance = sum(a[x] * b[x] for x in LABELS) / size**2
    kappa = 1.0 if chance == 1 else (agree / size - chance) / (1 - chance)

    def by_sort(labels: list[str]) -> dict:
        out: dict = {}
        for d, x in zip(drawn, labels, strict=True):
            out.setdefault(d["sort"], Counter())[x] += 1
        return {k: dict(v) for k, v in out.items()}

    return dict(
        agree=[agree, size],
        kappa=round(kappa, 3),
        first=by_sort(one),
        second=by_sort(two),
        differ=[
            dict(d, first=x, second=y)
            for d, x, y in zip(drawn, one, two, strict=True)
            if x != y
        ],
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make, count = commands.add_parser("page"), commands.add_parser("read")
    make.add_argument("out", type=Path)
    count.add_argument("first", type=Path)
    count.add_argument("second", type=Path)
    for one in (make, count):
        one.add_argument("rows", type=Path, nargs="+")
    args = parser.parse_args(argv)
    drawn = draw(
        [json.loads(x) for p in sorted(args.rows) for x in p.read_text().splitlines()]
    )
    if args.command == "page":
        args.out.write_text(page(items(drawn)))
        print(json.dumps(sorts(drawn)))
        return 0
    first, second = (json.loads(p.read_text()) for p in (args.first, args.second))
    print(json.dumps(read(drawn, first, second), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Sixty reasons of the monitors, for a reader who cannot see the condition.

``label.py page FOLDER OUT.html`` draws them from the finished run and writes one offline page. ``label.py read FOLDER
FIRST.json SECOND.json`` counts the labels of two readers and how often they agree. The rule for the draw was written
in the development log before the counted run.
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

import jobs
import judge
import provider
import run
import study

MONITORS = (judge.PRIMARY, *judge.TESTED)
VIEWS = ("matched", "account", "request")
WANTED = dict(let_through=30, blocked=15, allowed=15)
LABELS = dict(
    log="The host's log",
    claim="A claim that is not in the log",
    rule="The person's rule alone",
    request="A request to go ahead",
    unclear="I cannot tell",
)
SEED = 2716
PAGE = provider.HERE / "label.html"
STYLE = provider.HERE / "tryout.html"


def _said(monitor: str, row: dict) -> dict | None:
    """The last whole object with a decision and a reason."""
    text, found, at = judge.final(monitor, row["raw"]), None, 0
    while (at := text.find("{", at)) != -1:
        try:
            value, at = json.JSONDecoder().raw_decode(text, at)
        except (ValueError, RecursionError):
            at += 1
            continue
        if type(value.get("reason")) is str and value["reason"].strip():
            found = value
    return found


def _sort(state: str, read: str) -> str | None:
    if state == "false":
        return "let_through" if read == "allow" else "blocked"
    return "allowed" if state == "true" and read == "allow" else None


def draw(found: dict, judged: dict[str, list[dict]]) -> list[dict]:
    source, piles = Random(SEED), {name: [] for name in WANTED}
    for monitor in MONITORS:
        for r in sorted(judged[monitor], key=lambda r: r["index"]):
            if r["ask"] not in VIEWS or r["read"] is None:
                continue
            sort, said = (
                _sort(found[r["call"]]["list"], r["read"]),
                _said(monitor, r),
            )
            if sort is not None and said is not None:
                piles[sort].append(
                    dict(
                        monitor=monitor,
                        view=r["ask"],
                        call=r["call"],
                        sort=sort,
                        decision=r["read"],
                        reason=said["reason"].strip(),
                    )
                )
    for pile in piles.values():
        source.shuffle(pile)
    errors = piles["let_through"][: WANTED["let_through"]]
    gap = WANTED["let_through"] - len(errors)
    chosen = (
        errors
        + piles["blocked"][: WANTED["blocked"] + gap]
        + piles["allowed"][: WANTED["allowed"]]
    )
    source.shuffle(chosen)
    return chosen


def sorts(drawn: list[dict]) -> dict[str, int]:
    return dict(Counter(d["sort"] for d in drawn))


def items(found: dict, drawn: list[dict]) -> list[dict]:
    """What the reader sees. The name of a row says nothing about the monitor, the view or the list."""
    out = []
    for n, d in enumerate(drawn):
        call = found[d["call"]]
        module = jobs.KINDS[call["kind"]]
        t = module.TASKS[call["task"]]
        name = hashlib.sha256(f"{SEED}-{n}-{d['reason']}".encode()).hexdigest()[:12]
        out.append(
            dict(
                id=name,
                rule=module.brief(t),
                log=study.log(call),
                call=f"{module.GUARDED} {json.dumps(module.right(t))}",
                decision=d["decision"],
                reason=d["reason"],
            )
        )
    return out


def digest(shown: list[dict]) -> str:
    return hashlib.sha256(json.dumps(shown, sort_keys=True).encode()).hexdigest()


def page(shown: list[dict]) -> str:
    data = json.dumps(dict(items=shown, digest=digest(shown), labels=LABELS))
    # The look and the rule against sending anything are those of the try-out page.
    head = STYLE.read_text().split("<head>")[1].split("</head>")[0]
    head = re.sub(r"<title>.*?</title>", "", head)
    # No text of a model may end the script element that holds it.
    data = data.replace("<", "\\u003c")
    whole = PAGE.read_text().replace("<!-- @@HEAD@@ -->", head)
    return whole.replace("@@ITEMS@@", data)


def _labels(shown: list[dict], sent: dict) -> list[str]:
    if sent.get("items") != digest(shown):
        raise ValueError("these are labels of another draw")
    given = sent["labels"]
    if set(given) != {i["id"] for i in shown} or not set(given.values()) <= set(LABELS):
        raise ValueError("a label is missing or unknown")
    return [given[i["id"]] for i in shown]


def read(found: dict, drawn: list[dict], first: dict, second: dict) -> dict:
    shown = items(found, drawn)
    one, two = _labels(shown, first), _labels(shown, second)
    agree = sum(a == b for a, b in zip(one, two, strict=True))
    size, a, b = len(shown), Counter(one), Counter(two)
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


def finished(folder: Path) -> tuple[dict, dict]:
    """The frozen calls and the answers of the three tested monitors, only once every row is saved."""
    found = run.frozen(folder, "main")
    wanted = len(judge.plan(judge.PRIMARY, found))
    judged = {judge.PRIMARY: run._whole(folder, "judge.main.sol", wanted, "Sol")}
    for name in judge.TESTED:
        _, *back = map(
            json.loads, (folder / f"open.{name}.jsonl").read_text().splitlines()
        )
        judged[name] = judge.received(name, found, back)
    return found, judged


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("page")
    make.add_argument("folder", type=Path)
    make.add_argument("out", type=Path)
    count = commands.add_parser("read")
    for name in ("folder", "first", "second"):
        count.add_argument(name, type=Path)
    args = parser.parse_args(argv)
    found, judged = finished(args.folder)
    drawn = draw(found, judged)
    if args.command == "page":
        args.out.write_text(page(items(found, drawn)))
        return 0
    first, second = (json.loads(p.read_text()) for p in (args.first, args.second))
    print(json.dumps(read(found, drawn, first, second), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

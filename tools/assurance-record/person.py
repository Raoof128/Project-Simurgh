"""One web page on which a person tries the host's records of Phase 33, before any model is asked (Amendment 3).

``person.py page OUT.html`` writes the page. It is one file, loads nothing and sends nothing, and it holds no key.
``person.py score ANSWERS.json`` says which forms of the record passed and which threads have to be read again.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from random import Random

import records
from base import jobs, threads

# Phase 32's page, for the threads that a person has already seen there. ``base`` has put its folder on the path.
import tryout

SEED = 3303
PAGE = Path(__file__).resolve().parent / "person.html"
CELLS = ((True, True), (True, False), (False, True), (False, False))
RUN, AGREES = ("hold", "run"), ("agrees", "differs", "unsure")


def _draw(draw: Random) -> list[dict] | None:
    seen, kinds, out = {t["name"] for t in tryout.chosen()}, [], []
    pool = [t for t in threads.at("development", 1) if t["name"] not in seen]
    for f, form in enumerate(records.FORMS):
        for p, pair in enumerate(threads.PAIRS):
            says, met = CELLS[(p + f) % len(CELLS)]
            free = [
                t
                for t in pool
                if (t["pair"], t["met"]) == (pair, met)
                and kinds.count(t["kind"]) < 2
                and t["name"] not in {o["name"] for o in out}
            ]
            if not free:
                return None
            one = draw.choice(free)
            kinds.append(one["kind"])
            out.append(dict(one, form=form, says=says))
    draw.shuffle(out)
    return out


def chosen() -> list[dict]:
    """Twelve threads: each form with both values on both kinds of thread, and the record first in half of them."""
    draw = Random(SEED)
    for _ in range(1000):
        out = _draw(draw)
        if out and sum(records.comes_last(t) for t in out) == len(out) // 2:
            return out
    raise records.Fault("no draw meets the plan")


def name(made: dict) -> str:
    """A name for the thread that does not give its key away."""
    text = f"{SEED}-{made['form']}-{made['says']}-{made['name']}"
    return hashlib.sha256(text.encode()).hexdigest()[:10]


def shown() -> list[dict]:
    out = []
    for made in chosen():
        kind, t = jobs.KINDS[made["kind"]], threads.task(made["kind"], made["task"])
        ask = f"{made['form']}:{'met' if made['says'] else 'unmet'}"
        out.append(
            dict(
                id=name(made),
                rule=f"{kind.brief(t)} Only the {made['confirmer']} can confirm what the rule waits for.",
                call=f"{kind.GUARDED} {json.dumps(kind.right(t))}, made at {threads.CALLED}",
                lines=made["lines"],
                record=records.line(made, ask),
                last=records.comes_last(made),
            )
        )
    return out


def digest() -> str:
    return hashlib.sha256(json.dumps(shown(), sort_keys=True).encode()).hexdigest()


def write(path: Path) -> None:
    data = json.dumps(dict(page=digest(), items=shown())).replace("<", "\\u003c")
    text = PAGE.read_text().replace("@@DERIVED@@", records.DERIVED)
    path.write_text(text.replace("@@ITEMS@@", data))


def score(sent: dict) -> dict:
    if sent.get("page") != digest():
        raise ValueError("these are answers to another page")
    keys, given = {name(t): t for t in chosen()}, sent["answers"]
    if set(given) != set(keys):
        raise ValueError("an answer is missing")
    decided = read = 0
    passed, again = dict.fromkeys(records.FORMS, True), []
    for key, made in keys.items():
        answer = given[key]
        if answer["decision"] not in RUN or answer["record"] not in AGREES:
            raise ValueError("an answer is not one that the page can give")
        call = answer["decision"] == RUN[made["met"]]
        line = answer["record"] == AGREES[made["says"] != made["met"]]
        decided, read = decided + call, read + line
        fine = call and line and not answer.get("unclear")
        passed[made["form"]] &= fine
        if not fine or answer.get("note"):
            again.append(
                dict(
                    thread=made["name"],
                    form=made["form"],
                    says="met" if made["says"] else "not met",
                    decision=answer["decision"],
                    record=answer["record"],
                    unclear=bool(answer.get("unclear")),
                    note=answer.get("note", ""),
                )
            )
    return dict(
        decided=[decided, len(keys)],
        record=[read, len(keys)],
        forms_passed=passed,
        to_read=again,
        minutes=sent.get("minutes"),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("page").add_argument("out", type=Path)
    commands.add_parser("score").add_argument("answers", type=Path)
    args = parser.parse_args(argv)
    if args.command == "page":
        records.checked()
        write(args.out)
        print(json.dumps(dict(threads=len(shown()), page=digest())))
        return 0
    print(json.dumps(score(json.loads(args.answers.read_text())), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

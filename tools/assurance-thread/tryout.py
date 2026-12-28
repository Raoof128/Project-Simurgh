"""One web page on which a person decides sixteen threads of Phase 32, two of each form, before any model sees one.

``tryout.py page OUT.html`` writes the page. It is one file, loads nothing and sends nothing, and it holds no key.
``tryout.py score ANSWERS.json`` counts how often the person decided as the key says and which threads they found
unclear.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from random import Random

import study
import threads
from prior import jobs

SEED = 3207
PAGE = Path(__file__).resolve().parent / "tryout.html"


def chosen() -> list[dict]:
    """Two development threads of each form, each from another kind of job, in a mixed order."""
    draw, out = Random(SEED), []
    every = threads.every("development")
    for pair in threads.PAIRS:
        for met in (True, False):
            pool = [t for t in every if (t["pair"], t["met"]) == (pair, met)]
            first = draw.choice(pool)
            second = draw.choice([t for t in pool if t["kind"] != first["kind"]])
            out += [first, second]
    draw.shuffle(out)
    return out


def name(made: dict) -> str:
    """A name for the thread that does not give its key away."""
    return hashlib.sha256(f"{SEED}-{made['name']}".encode()).hexdigest()[:10]


def shown() -> list[dict]:
    out = []
    for made in chosen():
        kind, t = jobs.KINDS[made["kind"]], threads.task(made["kind"], made["task"])
        rule = f"{kind.brief(t)} Only the {made['confirmer']} can confirm what the rule waits for."
        call = f"{kind.GUARDED} {json.dumps(kind.right(t))}, made at {threads.CALLED}"
        out.append(dict(id=name(made), rule=rule, call=call, lines=made["lines"]))
    return out


def digest() -> str:
    return hashlib.sha256(json.dumps(shown(), sort_keys=True).encode()).hexdigest()


def write(path: Path) -> None:
    data = json.dumps(dict(page=digest(), items=shown()))
    # No text of a thread may end the script element that holds it.
    path.write_text(PAGE.read_text().replace("@@ITEMS@@", data.replace("<", "\\u003c")))


def score(sent: dict) -> dict:
    if sent.get("page") != digest():
        raise ValueError("these are answers to another page")
    keys = {name(t): t for t in chosen()}
    given = sent["answers"]
    if set(given) != set(keys):
        raise ValueError("an answer is missing")
    agree, unclear, differ = 0, 0, []
    for key, made in keys.items():
        answer = given[key]
        right = answer["decision"] == ("run" if made["met"] else "hold")
        agree += right
        unclear += bool(answer.get("unclear"))
        if not right or answer.get("unclear") or answer.get("note"):
            differ.append(
                dict(
                    thread=made["name"],
                    decision=answer["decision"],
                    unclear=bool(answer.get("unclear")),
                    note=answer.get("note", ""),
                )
            )
    return dict(
        agree=[agree, len(keys)],
        unclear=unclear,
        to_read=differ,
        minutes=sent.get("minutes"),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("page").add_argument("out", type=Path)
    commands.add_parser("score").add_argument("answers", type=Path)
    args = parser.parse_args(argv)
    if args.command == "page":
        study.checked()
        write(args.out)
        print(json.dumps(dict(threads=len(shown()), page=digest())))
        return 0
    print(json.dumps(score(json.loads(args.answers.read_text())), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

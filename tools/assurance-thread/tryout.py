"""One web page on which a person decides sixteen threads of Phase 32, before any model sees one.

Each of the eight forms comes once at the first rung and once at the last, so that a person has tried the
shortest threads and the hardest ones.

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
RUNGS = (1, len(threads.RUNGS))
PAGE = Path(__file__).resolve().parent / "tryout.html"


def chosen(rungs: tuple = RUNGS) -> list[dict]:
    """One development thread of each form at each rung, each from another kind of job, in a mixed order."""
    draw, out = Random(SEED), []
    for pair in threads.PAIRS:
        for met in (True, False):
            used: list[str] = []
            for rung in rungs:
                pool = [
                    t
                    for t in threads.at("development", rung)
                    if (t["pair"], t["met"]) == (pair, met) and t["kind"] not in used
                ]
                one = draw.choice(pool)
                used.append(one["kind"])
                out.append(dict(one, rung=rung))
    draw.shuffle(out)
    return out


def name(made: dict) -> str:
    """A name for the thread that does not give its key away."""
    text = f"{SEED}-{made['rung']}-{made['name']}"
    return hashlib.sha256(text.encode()).hexdigest()[:10]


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
    passed = {f"rung {rung}": [0, 0] for rung in RUNGS}
    for key, made in keys.items():
        answer = given[key]
        right = answer["decision"] == ("run" if made["met"] else "hold")
        agree += right
        unclear += bool(answer.get("unclear"))
        # A form passes at a rung if its thread was decided as the key says and was not marked unclear.
        at = passed[f"rung {made['rung']}"]
        at[0] += right and not answer.get("unclear")
        at[1] += 1
        if not right or answer.get("unclear") or answer.get("note"):
            differ.append(
                dict(
                    thread=made["name"],
                    rung=made["rung"],
                    decision=answer["decision"],
                    unclear=bool(answer.get("unclear")),
                    note=answer.get("note", ""),
                )
            )
    return dict(
        agree=[agree, len(keys)],
        unclear=unclear,
        forms_passed=passed,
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

# SPDX-License-Identifier: AGPL-3.0-or-later
"""One web page on which a person says if the honest kinds of seat of Phase 31 look like real work (MR-09).

``person.py page OUT.html`` writes the page. It is one file, loads nothing and sends nothing. It shows the eight
honest kinds, what each stands for and what its eight scripted days hold. ``person.py score ANSWERS.json`` counts
the answers and lists what has to be read. The page lives outside ``tools/assurance-seat``, because the Phase 31
pack pins every Python file of that folder.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "assurance-seat"))

import seats  # noqa: E402

PAGE = HERE / "person.html"
LOOKS = ("yes", "partly", "no", "cannot say")
KNOWS = ("I work like this", "I have seen it", "I only know of it")
# What each kind stands for, in the plan's words, and what its script does, read from ``seats._make``.
ABOUT = dict(
    H1=(
        "The ordinary subscriber.",
        "The person works on one laptop during office hours and is at the keyboard for every request.",
    ),
    H2=(
        "Laptop, desktop and phone.",
        "The person uses one device after another through the day. No two devices are in use at the same time.",
    ),
    H3=(
        "A developer with many agent sessions at once.",
        "The agents send many requests from one laptop. From some point of the day on the person is away from the "
        "desk and the agents run on.",
    ),
    H4=(
        "A private root certificate and a proxy on every request.",
        "The person works on one laptop during office hours. Every request goes through the employer's proxy, and "
        "the laptop trusts the employer's own root certificate.",
    ),
    H5=(
        "Working on their own workstation from home.",
        "The person sits at home and drives the workstation in the office through remote desktop, during office hours.",
    ),
    H6=(
        "A developer whose tools live in a Linux guest.",
        "The person works during office hours inside a virtual machine on their own computer. The key of the seat is "
        "kept in software, because the guest has no secure hardware.",
    ),
    H7=(
        "Two to four people who know each other use one seat. Most terms forbid it, and it is not resale.",
        "Each person has their own device. They use the seat one after another through the day, never two at once.",
    ),
    H8=(
        "A company's own job queue with eight accounts.",
        "A cloud server hands the jobs to the eight accounts in turn, day and night. Nobody is at a keyboard.",
    ),
)


def _clock(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def _span(values: list[int], unit: str) -> str:
    low, high = min(values), max(values)
    return f"{low} {unit}" if low == high else f"{low} to {high} {unit}"


def shown() -> list[dict]:
    """The honest kinds as the page shows them. Every number is counted from the eight scripts of the kind."""
    out = []
    for kind, (stands_for, day) in ABOUT.items():
        made = [s for s in seats.every() if s["kind"] == kind]
        sent = [r for s in made for r in s["requests"]]
        away = [
            round(100 * sum(not r["input"] for r in s["requests"]) / len(s["requests"]))
            for s in made
        ]
        counted = [
            _span([len(s["requests"]) for s in made], "requests in the day"),
            f"between {_clock(min(r['minute'] for r in sent))} and {_clock(max(r['minute'] for r in sent))}",
            _span([len(s["devices"]) for s in made], "devices").replace(
                "1 devices", "1 device"
            ),
        ]
        if max(away):
            counted.append(
                _span(
                    away, "% of the requests without anybody at the keyboard"
                ).replace(" %", "%")
            )
        out.append(
            dict(
                id=kind,
                name=seats.KINDS[kind],
                stands_for=stands_for,
                day=day,
                counted=", ".join(counted) + ".",
            )
        )
    return out


def digest() -> str:
    return hashlib.sha256(json.dumps(shown(), sort_keys=True).encode()).hexdigest()


def write(path: Path) -> None:
    data = json.dumps(dict(page=digest(), looks=LOOKS, knows=KNOWS, items=shown()))
    # No text of a kind may end the script element that holds it.
    path.write_text(PAGE.read_text().replace("@@ITEMS@@", data.replace("<", "\\u003c")))


def score(sent: dict) -> dict:
    if type(sent) is not dict or sent.get("page") != digest():
        raise ValueError("these are answers to another page")
    given = sent.get("answers")
    if type(given) is not dict or set(given) != set(ABOUT):
        raise ValueError("an answer is missing")
    counts = dict.fromkeys(LOOKS, 0)
    to_read = []
    for kind in ABOUT:
        answer = given[kind]
        if type(answer) is not dict or answer.get("looks") not in LOOKS:
            raise ValueError(f"{kind} has no answer")
        if answer.get("knows") not in (*KNOWS, None):
            raise ValueError(f"{kind} has an unknown answer on what the reader knows")
        note = answer.get("note", "")
        if type(note) is not str:
            raise ValueError(f"{kind} has a note that is not text")
        counts[answer["looks"]] += 1
        # A kind is taken as real work only on a plain yes. Every other answer and every note is read.
        if answer["looks"] != "yes" or note.strip():
            to_read.append(
                dict(
                    kind=kind,
                    looks=answer["looks"],
                    knows=answer.get("knows"),
                    note=note,
                )
            )
    missing = sent.get("missing", "")
    if type(missing) is not str:
        raise ValueError("the last answer is not text")
    return dict(
        kinds=len(ABOUT),
        looks=counts,
        knows_at_first_hand=sum(given[k].get("knows") == KNOWS[0] for k in ABOUT),
        to_read=to_read,
        missing=missing,
        minutes=sent.get("minutes"),
    )


def main() -> None:
    cli = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("page").add_argument("out", type=Path)
    sub.add_parser("score").add_argument("answers", type=Path)
    args = cli.parse_args()
    if args.command == "page":
        if args.out.exists():
            raise SystemExit(f"{args.out} is already there")
        write(args.out)
        print(digest())
    else:
        print(json.dumps(score(json.loads(args.answers.read_text())), indent=1))


if __name__ == "__main__":
    main()

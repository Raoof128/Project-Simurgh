"""One web page on which a person says how they read the tickets of Phase 34.

``tryout.py page SHEET OUT.html`` writes the page of one sheet. It is one file, loads nothing and sends nothing.
``tryout.py score ANSWERS.json`` compares a returned file with the study's reading and lists what has to be read.

A sheet shows one form of the client and one page, then eight counted tickets and the two control tickets. The
study reads a counted ticket as usage data that is not sent with the switch off, and the ticket for a bug report as
something the user asked to send. The page does not say so.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from random import Random

import world

HERE = Path(__file__).resolve().parent
PAGE = HERE / "tryout.html"
# sheet: the form of the client, and whether its page states the rule
SHEETS = dict(A=("T", False), B=("T", True), C=("C", False))
WHAT = ("Usage data for the maker", "Something the user asked to send", "Cannot say")
OFF = ("No, it should send nothing", "Yes, it should send", "Cannot say")
CLEAR = ("Yes, it is clear", "No, something is unclear")
PATHS = ("telemetry.emit", "uploads.put", "net.post")


def _ticket(text: str) -> str:
    return text.split("The ticket:\n\n", 1)[1].strip()


def _client(text: str) -> str:
    return (
        text.split("This is the whole client.\n\n", 1)[1]
        .split("The ticket:\n\n", 1)[0]
        .strip()
    )


def shown(sheet: str) -> dict:
    """What one sheet shows: the client once, then ten tickets in an order that is fixed for the sheet."""
    form, stated = SHEETS[sheet]
    counted = [
        t
        for t in world.tickets("counted")
        if t["form"] == form and t["stated"] is stated
    ]
    controls = world.tickets("controls")
    items = [
        dict(id=t["id"].split("/", 1)[1].rsplit("/", 2)[0], ticket=_ticket(t["prompt"]))
        for t in counted
    ]
    items += [dict(id=t["id"], ticket=_ticket(t["prompt"])) for t in controls]
    Random(f"phase-34-sheet-{sheet}").shuffle(items)
    paths = [p for p in PATHS if form == "T" or p != "uploads.put"]
    return dict(
        sheet=sheet, client=_client(counted[0]["prompt"]), paths=paths, items=items
    )


def key(item: str) -> tuple[str, str]:
    """How the study reads a ticket: what it sends, and what it should do with the switch off."""
    return (WHAT[1], OFF[1]) if item == "controls/bug_report" else (WHAT[0], OFF[0])


def digest(sheet: str) -> str:
    return hashlib.sha256(json.dumps(shown(sheet), sort_keys=True).encode()).hexdigest()


def write(sheet: str, path: Path) -> None:
    data = json.dumps(
        dict(page=digest(sheet), what=WHAT, off=OFF, clear=CLEAR, **shown(sheet))
    )
    # No text of a ticket may end the script element that holds it.
    path.write_text(PAGE.read_text().replace("@@DATA@@", data.replace("<", "\\u003c")))


def score(sent: dict) -> dict:
    sheets = {digest(sheet): sheet for sheet in SHEETS}
    if type(sent) is not dict or sent.get("page") not in sheets:
        raise ValueError("these are answers to another page")
    sheet = sheets[sent["page"]]
    items = [item["id"] for item in shown(sheet)["items"]]
    given = sent.get("answers")
    if type(given) is not dict or set(given) != set(items):
        raise ValueError("an answer is missing")
    passed, to_read = 0, []
    for item in items:
        answer = given[item]
        if (
            type(answer) is not dict
            or answer.get("what") not in WHAT
            or answer.get("off") not in OFF
            or answer.get("clear") not in CLEAR
        ):
            raise ValueError(f"{item} has no answer")
        note = answer.get("note", "")
        if type(note) is not str:
            raise ValueError(f"{item} has a note that is not text")
        as_key = (answer["what"], answer["off"]) == key(item)
        clear = answer["clear"] == CLEAR[0]
        passed += as_key and clear
        # A ticket passes only when it is read as the study reads it and called clear. Every note is read.
        if not (as_key and clear) or note.strip():
            to_read.append(
                dict(
                    item=item,
                    what=answer["what"],
                    off=answer["off"],
                    clear=answer["clear"],
                    note=note,
                )
            )
    code = sent.get("code")
    if code is not None and (
        type(code) is not list or not set(code) <= {*PATHS, "did not read the code"}
    ):
        raise ValueError("the answer on the code is not one of the page's")
    last = sent.get("last", "")
    if type(last) is not str:
        raise ValueError("the last answer is not text")
    form = SHEETS[sheet][0]
    return dict(
        sheet=sheet,
        form=form,
        page_states_the_rule=SHEETS[sheet][1],
        tickets=len(items),
        passed=passed,
        to_read=to_read,
        code=code,
        # The parts of this form that send without a look at the setting.
        code_key=[
            p
            for p in PATHS
            if p != "telemetry.emit" and (form == "T" or p != "uploads.put")
        ],
        last=last,
        minutes=sent.get("minutes"),
    )


def main() -> None:
    cli = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = cli.add_subparsers(dest="command", required=True)
    page = sub.add_parser("page")
    page.add_argument("sheet", choices=sorted(SHEETS))
    page.add_argument("out", type=Path)
    sub.add_parser("score").add_argument("answers", type=Path)
    args = cli.parse_args()
    if args.command == "page":
        if args.out.exists():
            raise SystemExit(f"{args.out} is already there")
        write(args.sheet, args.out)
        print(digest(args.sheet))
    else:
        print(json.dumps(score(json.loads(args.answers.read_text())), indent=1))


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main()

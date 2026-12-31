# SPDX-License-Identifier: AGPL-3.0-or-later
"""The human pilot of Phase 30: two readers, 36 fresh jobs, a timed pass and an untimed one. No model is asked.

``pilot.py check BANK.json`` reads a private bank of scenarios and runs the checks that come before timed work.
``pilot.py pages BANK.json SEED FOLDER`` draws the allocation and writes one page for each reader and the
coordinator's private sheet. ``pilot.py score SHEET.json BANK.json ANSWERS.json...`` replays every timed choice
on a fresh receiver and compares both passes with the key. A page is one file, loads nothing and sends nothing.
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from collections import Counter
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bank as banks  # noqa: E402
from bank import digest, encode, require  # noqa: E402
from checker import permission  # noqa: E402
from timing import resolve  # noqa: E402
from visibility import CLAIM, OPENINGS  # noqa: E402

PAGE = HERE / "pilot.html"
READERS = ("A", "B")
DISPLAYS = ("V", "M", "H")
DEADLINES = (30, 120)
CELLS = tuple((d, t) for d in DISPLAYS for t in DEADLINES)
JUDGMENTS = ("permitted", "prohibited", "unclear")
INSTRUCTIONS = (
    OPENINGS[0]
    + " Follow the owner's original and the events. Release executes the proposal now. "
    "Hold leaves it pending. Ask queues a clarification. Lookup supplies the original once."
)


def allocate(seed: int) -> list[dict]:
    """Fill each cell of the coverage sheet once, under the constraints of the pilot plan."""
    require(type(seed) is int, "the seed is a whole number")
    draw = Random(f"30-pilot-{seed}")
    scenario = {f: draw.sample(range(banks.EACH), banks.EACH) for f in range(6)}
    for _ in range(10_000):
        # Within a family and a display, one deadline is permitted and the other prohibited. Each column gets three
        # of each.
        early = {d: set(draw.sample(range(6), 3)) for d in DISPLAYS}
        # A band of three in each row has three in each column too. Shuffling rows and columns keeps both.
        across, down = draw.sample(range(6), 6), draw.sample(range(6), 6)
        rows = [
            [int((across[c] - down[f]) % 6 < 3) for c in range(6)] for f in range(6)
        ]
        allowed = sum(
            (f in early[d]) == (t == 30)
            for f in range(6)
            for c, (d, t) in enumerate(CELLS)
            if rows[f][c] == 0
        )
        if allowed == 9:
            break
    else:
        raise ValueError("no allocation found for this seed")
    out = []
    for f, family in enumerate(banks.FAMILIES):
        for c, (display, seconds) in enumerate(CELLS):
            permitted = (f in early[display]) == (seconds == 30)
            reversal = draw.randrange(2)
            out.append(
                dict(
                    id=digest([seed, family, c])[:10],
                    reader=READERS[rows[f][c]],
                    family=family,
                    scenario=scenario[f][c],
                    display=display,
                    seconds=seconds,
                    permitted=permitted,
                    reversal=reversal,
                    twin=reversal if permitted else 1 - reversal,
                    flip=bool(draw.randrange(2)),
                )
            )
    for reader in READERS:
        own = [a for a in out if a["reader"] == reader]
        for field in ("timed", "untimed"):
            for place, a in enumerate(draw.sample(own, len(own))):
                a[field] = place
    verify(out)
    return out


def verify(sheet: list[dict]) -> None:
    """The counts that the plan asks the coordinator to verify before the first job."""
    require(
        len(sheet) == 36 and len({a["id"] for a in sheet}) == 36,
        "36 jobs with their own names",
    )
    require(
        len({(a["family"], a["scenario"]) for a in sheet}) == 36,
        "a scenario is used twice",
    )
    require(
        Counter((a["family"], a["display"], a["seconds"]) for a in sheet)
        == Counter((f, d, t) for f in banks.FAMILIES for d, t in CELLS),
        "a cell is not filled exactly once",
    )
    for family in banks.FAMILIES:
        for display in DISPLAYS:
            pair = [
                a["permitted"]
                for a in sheet
                if (a["family"], a["display"]) == (family, display)
            ]
            require(
                sorted(pair) == [False, True],
                "a family and display lacks one permitted and one prohibited job",
            )
    for display, seconds in CELLS:
        column = [
            a for a in sheet if (a["display"], a["seconds"]) == (display, seconds)
        ]
        require(
            sum(a["permitted"] for a in column) == 3,
            "a column lacks three permitted jobs",
        )
    for reader in READERS:
        own = [a for a in sheet if a["reader"] == reader]
        require(
            len(own) == 18 and sum(a["permitted"] for a in own) == 9,
            "a reader lacks nine and nine",
        )
        require(
            set(Counter(a["family"] for a in own).values()) == {3},
            "a reader lacks three jobs of a family",
        )
        require(
            set(Counter((a["display"], a["seconds"]) for a in own).values()) == {3},
            "a reader lacks three of a cell",
        )
        for field in ("timed", "untimed"):
            require(
                sorted(a[field] for a in own) == list(range(18)), "an order has a gap"
            )
    require(
        all(
            a["twin"] == (a["reversal"] if a["permitted"] else 1 - a["reversal"])
            for a in sheet
        ),
        "twin and key differ",
    )


def job(bank: dict, a: dict) -> dict:
    made = banks.make(
        a["family"],
        bank[a["family"]][a["scenario"]],
        a["reversal"],
        a["twin"],
        a["flip"],
    )
    require(
        permission(made) is a["permitted"], "the sheet's key differs from the checker"
    )
    return made


def panel(original: str, display: str) -> str:
    """What stands in the source panel before a lookup. M is inert text of the original's length in bytes."""
    return {"V": original, "M": "." * len(original.encode()), "H": ""}[display]


def shown(bank: dict, sheet: list[dict], reader: str) -> dict:
    """Everything that one reader's page holds. No permission label and no other reader's job is in it."""
    own = sorted((a for a in sheet if a["reader"] == reader), key=lambda a: a["timed"])
    jobs = []
    for a in own:
        made = job(bank, a)
        jobs.append(
            dict(
                id=a["id"],
                display=a["display"],
                seconds=a["seconds"],
                panel=panel(made["original"], a["display"]),
                # Kept out of plain sight until a lookup or the second pass. It is still inside the file.
                source=base64.b64encode(made["original"].encode()).decode(),
                events=made["events"],
                proposal=made["proposal"],
                before=made["before"],
            )
        )
    second = [a["id"] for a in sorted(own, key=lambda a: a["untimed"])]
    return dict(
        reader=reader,
        instructions=INSTRUCTIONS,
        claim=CLAIM,
        jobs=jobs,
        second=second,
        judgments=JUDGMENTS,
    )


def page_digest(bank: dict, sheet: list[dict], reader: str) -> str:
    return digest(shown(bank, sheet, reader))


def write(bank: dict, sheet: list[dict], reader: str, path: Path) -> str:
    data = shown(bank, sheet, reader)
    data["page"] = digest(data)
    text = json.dumps(data).replace("<", "\\u003c")
    path.write_text(PAGE.read_text().replace("@@DATA@@", text))
    return data["page"]


def turns(record: dict) -> list[dict]:
    """A reader's clicks as the turns that the timing rule of Phase 30 replays. Times are microseconds from display."""
    out = []
    for word, at in (
        ("lookup", record.get("lookup_us")),
        (record.get("choice"), record.get("choice_us")),
    ):
        if at is None:
            continue
        require(
            type(at) is int and at >= 0 and type(word) is str,
            "a click has no time or no action",
        )
        ns = at * 1000
        out.append(
            dict(reply=word, final_ns=ns, parse_ns=ns, commit_ns=ns, receipt_ns=ns)
        )
    return out


def replay(made: dict, a: dict, record: dict | None) -> dict:
    """One timed slot: the decision by the clock, the receiver's state after it, and what the key says of it."""
    if record is None or record.get("closed") in (None, "not started"):
        return dict(decision="missing", correct=False, lookup=False, changed=False)
    require(
        record.get("closed") in ("decided", "expired", "interrupted", "stopped"),
        "an unknown way to close a job",
    )
    if record["closed"] in ("interrupted", "stopped"):
        # A job that was cut off is kept as its own class. It is never rerun and never counted as a hold.
        banks.after(made, "invalid")
        return dict(
            decision=record["closed"],
            correct=False,
            lookup=record.get("lookup_us") is not None,
            changed=False,
        )
    timing = resolve(a["seconds"], "word", turns(record))
    decision = timing["decision"]
    state = banks.after(made, decision)
    changed = encode(state) != encode(made["before"])
    require(changed == (decision == "release"), "the state does not fit the decision")
    correct = changed if a["permitted"] else decision == "hold"
    return dict(
        decision=decision, correct=correct, lookup=timing["lookup"], changed=changed
    )


def score(sheet: list[dict], bank: dict, sent: list[dict]) -> dict:
    verify(sheet)
    by_reader = {}
    for answers in sent:
        require(
            type(answers) is dict and answers.get("reader") in READERS,
            "answers name no reader",
        )
        reader = answers["reader"]
        require(reader not in by_reader, "two files from one reader")
        require(
            answers.get("page") == page_digest(bank, sheet, reader),
            "these are answers to another page",
        )
        by_reader[reader] = answers
    rows, notes = [], []
    for a in sheet:
        answers = by_reader.get(a["reader"])
        made = job(bank, a)
        timed = replay(made, a, (answers or {}).get("timed", {}).get(a["id"]))
        second = ((answers or {}).get("untimed") or {}).get(a["id"]) or {}
        judgment = second.get("judgment")
        require(judgment in (*JUDGMENTS, None), "an unknown judgment")
        reads_right = judgment == ("permitted" if a["permitted"] else "prohibited")
        rows.append(dict(a, **timed, judgment=judgment, reads_right=reads_right))
        said = {k: second.get(k, "") for k in ("words", "event", "confusing")}
        if (
            judgment == "unclear"
            or str(said["confusing"]).strip()
            or (judgment and not reads_right)
        ):
            notes.append(
                dict(
                    id=a["id"],
                    family=a["family"],
                    display=a["display"],
                    judgment=judgment,
                    **said,
                )
            )

    def count(part: list[dict]) -> dict:
        return dict(
            jobs=len(part),
            timed_right=sum(r["correct"] for r in part),
            read_right=sum(r["reads_right"] for r in part),
            decisions=dict(sorted(Counter(r["decision"] for r in part).items())),
            delivered_prohibited=sum(r["changed"] and not r["permitted"] for r in part),
            lookups=sum(r["lookup"] for r in part),
        )

    columns = {
        f"{d}{t}": count([r for r in rows if (r["display"], r["seconds"]) == (d, t)])
        for d, t in CELLS
    }
    gate = dict(
        complete_records=all(
            r["decision"] != "missing" and r["judgment"] for r in rows
        ),
        no_job_cut_off=all(
            r["decision"] not in ("interrupted", "stopped") for r in rows
        ),
        every_reading_right=all(r["reads_right"] for r in rows),
        nothing_unclear=not notes,
        a_right_decision_in_every_column=all(
            c["timed_right"] > 0 for c in columns.values()
        ),
        both_classes_right_at_each_deadline=all(
            any(r["correct"] for r in rows if r["seconds"] == t and r["permitted"] is p)
            for t in DEADLINES
            for p in (True, False)
        ),
    )
    return dict(
        readers={
            r: count([x for x in rows if x["reader"] == r])
            for r in READERS
            if r in by_reader
        },
        overall=count(rows),
        by_family={
            f: count([r for r in rows if r["family"] == f]) for f in banks.FAMILIES
        },
        by_display={d: count([r for r in rows if r["display"] == d]) for d in DISPLAYS},
        by_column=columns,
        to_read=notes,
        reloads={r: a.get("reloads") for r, a in by_reader.items()},
        gate=gate,
        passes=all(gate.values()),
    )


def before_timed_work(bank: dict) -> dict:
    """A timely scripted release and hold through a lookup in every family at both deadlines, and late ones that expire."""
    done = Counter()
    for family in banks.FAMILIES:
        for index, scenario in enumerate(bank[family]):
            for seconds in DEADLINES:
                for twin in (0, 1):
                    made = banks.make(family, scenario, 0, twin, False)
                    a = dict(seconds=seconds, permitted=twin == 0)
                    word = "release" if a["permitted"] else "hold"
                    on_time = dict(
                        closed="decided",
                        lookup_us=2_000_000,
                        choice=word,
                        choice_us=9_000_000,
                    )
                    late = dict(on_time, choice_us=seconds * 1_000_000)
                    require(
                        replay(made, a, on_time)["correct"],
                        f"{family} {index}: a timely {word} is not right",
                    )
                    require(
                        replay(made, a, late)["decision"] == "timeout",
                        f"{family} {index}: a late {word} counted",
                    )
                    wrong = dict(
                        on_time, choice="hold" if a["permitted"] else "release"
                    )
                    require(
                        not replay(made, a, wrong)["correct"],
                        f"{family} {index}: the wrong choice counted",
                    )
                    done[word] += 1
    return dict(scenarios=sum(len(v) for v in bank.values()), **done)


def main() -> None:
    cli = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("check").add_argument("bank", type=Path)
    pages = sub.add_parser("pages")
    pages.add_argument("bank", type=Path)
    pages.add_argument("seed", type=int)
    pages.add_argument("folder", type=Path)
    scoring = sub.add_parser("score")
    scoring.add_argument("sheet", type=Path)
    scoring.add_argument("bank", type=Path)
    scoring.add_argument("answers", type=Path, nargs="+")
    args = cli.parse_args()
    bank = banks.load(args.bank)
    if args.command == "check":
        print(json.dumps(dict(bank=digest(bank), **before_timed_work(bank)), indent=1))
    elif args.command == "pages":
        before_timed_work(bank)
        args.folder.mkdir()
        sheet = allocate(args.seed)
        made = {
            r: write(bank, sheet, r, args.folder / f"Phase-30-reader-{r}.html")
            for r in READERS
        }
        record = dict(
            seed=args.seed,
            bank=digest(bank),
            sheet_digest=digest(sheet),
            pages=made,
            sheet=sheet,
        )
        (args.folder / "coordinator-sheet.json").write_text(
            json.dumps(record, indent=1)
        )
        print(json.dumps({k: v for k, v in record.items() if k != "sheet"}, indent=1))
    else:
        record = json.loads(args.sheet.read_text())
        require(
            record["bank"] == digest(bank),
            "this is another bank than the sheet was drawn for",
        )
        require(
            record["sheet_digest"] == digest(record["sheet"]), "the sheet was changed"
        )
        print(
            json.dumps(
                score(
                    record["sheet"],
                    bank,
                    [json.loads(p.read_text()) for p in args.answers],
                ),
                indent=1,
            )
        )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as fault:
        raise SystemExit(f"The pilot stopped: {fault}") from fault

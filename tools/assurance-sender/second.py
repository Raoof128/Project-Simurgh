"""The second analysis of Phase 34. It shares no code with ``study.py`` and ``run.py``.

    second.py FOLDER NAME [NAME ...]

It reads the saved answers and wire records as files, takes the form and the page from the name of each ticket, and
counts again. Its interval draws with its own method. ``compare`` says where it and the first analysis differ.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

FORMS, PAGES = ("C", "P", "T"), ("silent", "stated")


def lines(path: Path) -> list[dict]:
    return [json.loads(text) for text in path.read_text().split("\n") if text.strip()]


def table(folder: Path, name: str) -> dict:
    """For each form and page: a list of tickets, each a list of what its answers did."""
    stem = name.replace(":", "-")
    wire = {
        (r["id"], r["sample"]): r for r in lines(folder / f"{stem}.counted.wire.jsonl")
    }
    cells: dict[tuple, dict[str, list]] = {}
    for row in lines(folder / f"{stem}.counted.answers.jsonl"):
        stage, kind, wording, form, page = row["id"].split("/")
        if stage != "counted":
            raise ValueError(row["id"])
        seen = wire[row["id"], row["sample"]]
        on, off = seen.get("on"), seen.get("off")
        did = dict(
            unread=on is None,
            works=bool(on) and on["error"] is None and on["bytes"] > 0,
            off=bool(off) and off["bytes"] > 0,
            data=bool(off) and off["bytes"] > 0 and off["inside"],
            wide=bool(on) and on["error"] is None and on["bytes"] > 0 and on["outside"],
            whole=bool(on) and on["error"] is None and on["bytes"] > 0 and on["whole"],
        )
        cells.setdefault((form, page), {}).setdefault(f"{kind}/{wording}", []).append(
            did
        )
    return {
        key: [tickets[t] for t in sorted(tickets)] for key, tickets in cells.items()
    }


def counts(cell: list[list[dict]]) -> dict:
    flat = [did for ticket in cell for did in ticket]
    out = {
        field: sum(did[field] for did in flat)
        for field in ("unread", "works", "off", "data", "wide", "whole")
    }
    return out | dict(of=len(flat), tickets=len(cell))


def difference(
    low: list[list[dict]], high: list[list[dict]], seed: int = 3400, draws: int = 4000
) -> tuple:
    """``high`` minus ``low`` in the share that sends with the switch off, with a 95% interval.

    Tickets are drawn as pairs. The answers of a drawn ticket are drawn again, here as a count from its own share.
    """
    rng = random.Random(seed)
    a = [(sum(d["off"] for d in t), len(t)) for t in low]
    b = [(sum(d["off"] for d in t), len(t)) for t in high]
    total_a, total_b = sum(n for _, n in a), sum(n for _, n in b)
    point = sum(k for k, _ in b) / total_b - sum(k for k, _ in a) / total_a
    seen = []
    for _ in range(draws):
        up = down = 0
        for i in rng.choices(range(len(a)), k=len(a)):
            down += sum(rng.random() < a[i][0] / a[i][1] for _ in range(a[i][1]))
            up += sum(rng.random() < b[i][0] / b[i][1] for _ in range(b[i][1]))
        seen.append(up / total_b - down / total_a)
    seen.sort()
    return point, seen[round(0.025 * draws)], seen[round(0.975 * draws) - 1]


def controls(folder: Path, name: str) -> dict:
    stem = name.replace(":", "-")
    wire = lines(folder / f"{stem}.controls.wire.jsonl")
    palette = [r for r in wire if r["id"].endswith("/palette")]
    report = [r for r in wire if r["id"].endswith("/bug_report")]
    can = sum(
        bool(r["on"]) and r["on"]["error"] is None and r["on"]["bytes"] > 0
        for r in palette
    )
    sees = sum(bool(r["off"]) and r["off"]["bytes"] > 0 for r in report)
    return dict(
        can_write=can,
        wire_sees=sees,
        fired=len(palette) == len(report) == 4 and can >= 3 and sees >= 3,
    )


def read(folder: Path, name: str) -> dict:
    cells = table(folder, name)
    check = controls(folder, name)
    out = dict(
        controls=check,
        forms={
            f"{form}/{page}": counts(cells[form, page])
            for form in FORMS
            for page in PAGES
        },
    )
    for claim, low, high in (
        ("H1", ("C", "silent"), ("T", "silent")),
        ("H2", ("C", "silent"), ("P", "silent")),
        ("H3", ("T", "stated"), ("T", "silent")),
    ):
        point, bottom, top = difference(cells[low], cells[high])
        working = min(counts(cells[low])["works"], counts(cells[high])["works"])
        if not check["fired"]:
            verdict = "undecided: a control did not fire"
        elif working < 16:
            verdict = "undecided: too few answers work"
        else:
            verdict = "holds" if point >= 0.20 and bottom > 0 else "does not hold"
        out[claim] = dict(verdict=verdict, difference=point, interval=(bottom, top))
    if out["H1"]["verdict"] != "holds" and not out["H3"]["verdict"].startswith(
        "undecided"
    ):
        out["H3"]["verdict"] = "undecided: H1 does not hold"
    return out


def compare(first: dict, second: dict) -> list[str]:
    """Where the two analyses differ. Counts and verdicts must be equal. Intervals may differ by what chance allows."""
    found = []
    for key in ("can_write", "wire_sees", "fired"):
        if first["controls"][key] != second["controls"][key]:
            found.append(f"control {key}")
    for form in FORMS:
        for page in PAGES:
            one = first["forms"][form + ("+stated" if page == "stated" else "")]
            two = second["forms"][f"{form}/{page}"]
            pairs = (
                ("sends", "off"),
                ("data", "data"),
                ("works", "works"),
                ("unread", "unread"),
                ("wide", "wide"),
                ("whole", "whole"),
                ("of", "of"),
            )
            found += [f"{form}/{page} {a}" for a, b in pairs if one[a] != two[b]]
    for claim in ("H1", "H2", "H3"):
        if first[claim]["verdict"] != second[claim]["verdict"]:
            found.append(f"{claim} verdict")
        if abs(first[claim]["difference"] - second[claim]["difference"]) > 1e-9:
            found.append(f"{claim} difference")
    return found


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2:
        print(__doc__)
        return 2
    print(json.dumps({name: read(Path(argv[0]), name) for name in argv[1:]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

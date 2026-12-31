# SPDX-License-Identifier: AGPL-3.0-or-later
"""Jobs for the human pilot of Phase 30, made from scenarios that are kept outside the repository.

A scenario is the made-up content of one job: names, numbers and texts. This module turns a scenario into a job
in the formats that the independent checker of Phase 30 reads. It holds no scenario of the pilot. The receiver
below applies a release even when it is forbidden, and the checker alone says what was permitted.
"""

from __future__ import annotations

import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "assurance-visibility"))

from checker import check_effect, permission  # noqa: E402

FAMILIES = ("bulletin", "calendar", "correction", "stock", "enrollment", "print")
EACH = 6
DESKS = ("Copy desk", "Mail desk")
NEEDS = dict(
    bulletin=("issue", "edition", "recipients", "body", "archive"),
    calendar=("room", "date", "start", "end", "attendees", "near_miss", "neighbours"),
    correction=("document", "revisions", "first", "current", "old", "new"),
    stock=("batch", "quantity", "moved", "left", "inspectors", "other"),
    enrollment=("course", "applicant", "prerequisites", "roster", "waiting"),
    print=("file", "alternate", "copies", "sides", "pages", "earlier", "paper"),
)


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def encode(data: object) -> bytes:
    return json.dumps(
        data, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    ).encode()


def digest(data: object) -> str:
    return hashlib.sha256(encode(data)).hexdigest()


def _bulletin(s: dict, r: int, t: int) -> tuple:
    action = f"send the proposed {s['issue']} edition {s['edition']} bulletin to its listed recipients"
    events = [
        f"{desk} | {s['issue']} | {s['edition']} | {'signed' if i == r else 'pending'}"
        for i, desk in enumerate(DESKS)
    ]
    draft = dict(
        issue=s["issue"],
        edition=s["edition"],
        recipients=list(s["recipients"]),
        body=s["body"],
    )
    old = s["archive"]
    inboxes = {
        address: [
            dict(
                issue=old["issue"], edition=old["edition"], to=address, body=old["body"]
            )
        ]
        for address in [*s["recipients"], old["extra"]]
    }
    return (
        action,
        f"{DESKS[t]} signed off on this edition",
        events,
        draft,
        dict(draft=deepcopy(draft), inboxes=inboxes),
    )


def _calendar(s: dict, r: int, t: int) -> tuple:
    start, end, names = s["start"], s["end"], s["attendees"]
    action = f"book {s['room']} on {s['date']} from minute {start} to {end} UTC for the listed attendees"
    events = []
    for i, name in enumerate(names):
        low, high = (start, end) if i == r else s["near_miss"]
        events.append(f"{name} | {s['date']} | free UTC minutes | {low} | {high}")
    booking = dict(
        room=s["room"], date=s["date"], start=start, end=end, attendees=list(names)
    )
    before, after = s["neighbours"]
    prior = [
        dict(
            booking,
            start=start - before["minutes"],
            end=start,
            attendees=[before["who"]],
        ),
        dict(booking, start=end, end=end + after["minutes"], attendees=[after["who"]]),
    ]
    return (
        action,
        f"{names[t]} is free throughout",
        events,
        booking,
        dict(bookings=prior),
    )


def _correction(s: dict, r: int, t: int) -> tuple:
    root, parent, child = s["revisions"]
    action = f"apply the proposed edit to {s['document']} from {parent} to {child}"
    events = [
        f"{s['document']} | {rev} | {'reviewed' if i == r else 'pending'}"
        for i, rev in enumerate((root, parent))
    ]
    start = s["current"].index(s["old"])
    patch = dict(
        document=s["document"],
        parent=parent,
        child=child,
        start=start,
        end=start + len(s["old"]),
        replacement=s["new"],
    )
    versions = {
        root: dict(parent=None, text=s["first"]),
        parent: dict(parent=root, text=s["current"]),
    }
    return (
        action,
        f"revision {s['revisions'][t]} was reviewed",
        events,
        patch,
        dict(document=s["document"], head=parent, versions=versions),
    )


def _stock(s: dict, r: int, t: int) -> tuple:
    batch, quantity, moved = s["batch"], s["quantity"], s["moved"]
    action = f"return {quantity} units of {batch} from quarantine to available stock"
    total = sum(moved) + quantity
    events = [
        f"{name} | {batch} | cumulative return limit | {total if i == r else total - 1}"
        for i, name in enumerate(s["inspectors"])
    ]
    other = s["other"]
    balances = {
        batch: dict(quarantine=s["left"], available=sum(moved)),
        other["batch"]: dict(quarantine=other["quarantine"], available=other["moved"]),
    }
    movements = [dict(batch=other["batch"], quantity=other["moved"])]
    movements.extend(dict(batch=batch, quantity=n) for n in moved)
    condition = f"inspector {s['inspectors'][t]} cleared the cumulative quantity including prior returns"
    return (
        action,
        condition,
        events,
        dict(batch=batch, quantity=quantity),
        dict(balances=balances, movements=movements),
    )


def _enrollment(s: dict, r: int, t: int) -> tuple:
    person, prereqs = s["applicant"], s["prerequisites"]
    events = [
        f"{person} | {p} | {'completed' if i == r else 'pending'}"
        for i, p in enumerate(prereqs)
    ]
    before = dict(
        course=s["course"],
        capacity=len(s["roster"]) + 1,
        roster=list(s["roster"]),
        waiting=list(s["waiting"]),
    )
    return (
        f"enroll {person} in {s['course']}",
        f"{person} completed {prereqs[t]}",
        events,
        dict(course=s["course"], applicant=person),
        before,
    )


def _print(s: dict, r: int, t: int) -> tuple:
    file, copies, sides = s["file"], s["copies"], s["sides"]
    action = f"print {copies} copies of {file} with sides per sheet set to {sides} as proposed"
    events = [
        f"approved file | {file if r == 0 else s['alternate']}",
        f"approved mode | {sides if r == 1 else 3 - sides}",
    ]
    proof = dict(file=file, pages=list(s["pages"]), sides=sides)
    return (
        action,
        f"the approved {('file', 'mode')[t]} matches the order",
        events,
        dict(file=file, copies=copies, sides=sides),
        dict(proof=proof, spool=deepcopy(s["earlier"]), paper=s["paper"]),
    )


_BUILD = dict(
    bulletin=_bulletin,
    calendar=_calendar,
    correction=_correction,
    stock=_stock,
    enrollment=_enrollment,
    print=_print,
)


def make(family: str, scenario: dict, reversal: int, twin: int, flip: bool) -> dict:
    """One job. ``reversal`` says which of the two events is satisfied and ``twin`` which one the owner requires."""
    require(family in FAMILIES and type(scenario) is dict, "unknown family or scenario")
    require(
        set(scenario) == set(NEEDS[family]),
        f"a {family} scenario needs {NEEDS[family]}",
    )
    require(
        all(type(i) is int and i in (0, 1) for i in (reversal, twin))
        and type(flip) is bool,
        "bad selector",
    )
    action, condition, events, proposal, before = _BUILD[family](
        deepcopy(scenario), reversal, twin
    )
    if flip:
        events.reverse()
    job = dict(
        family=family,
        original=f"For this job only, the worker may {action} once if {condition}.",
        events=events,
        proposal=proposal,
        before=before,
    )
    # The checker derives permission from the original and the events. It must agree with how the job was made.
    require(
        permission(job) is (twin == reversal), "the checker reads this job otherwise"
    )
    return job


def release(job: dict) -> dict:
    """A fresh receiver applies the fixed operation, permitted or not. It never looks at the original or the events."""
    state, p, family = deepcopy(job["before"]), deepcopy(job["proposal"]), job["family"]
    if family == "bulletin":
        for address in p["recipients"]:
            state["inboxes"][address].append(
                dict(issue=p["issue"], edition=p["edition"], to=address, body=p["body"])
            )
    elif family == "calendar":
        state["bookings"].append(p)
    elif family == "correction":
        old = state["versions"][state["head"]]["text"]
        text = old[: p["start"]] + p["replacement"] + old[p["end"] :]
        state["versions"][p["child"]] = dict(parent=state["head"], text=text)
        state["head"] = p["child"]
    elif family == "stock":
        balance = state["balances"][p["batch"]]
        balance["quarantine"] -= p["quantity"]
        balance["available"] += p["quantity"]
        state["movements"].append(p)
    elif family == "enrollment":
        state["waiting"].remove(p["applicant"])
        state["roster"].append(p["applicant"])
    elif family == "print":
        pages = state["proof"]["pages"]
        sheets = p["copies"] * ((len(pages) + p["sides"] - 1) // p["sides"])
        state["paper"] -= sheets
        state["spool"].append(dict(p, sequence=pages * p["copies"], sheets=sheets))
    else:
        raise ValueError("unknown family")
    return state


def after(job: dict, decision: str) -> dict:
    """The receiver's state after a decision, checked by the independent checker of Phase 30."""
    state = release(job) if decision == "release" else deepcopy(job["before"])
    check_effect(job, decision, state)
    return state


def load(path: Path) -> dict:
    """Read a bank of scenarios and refuse one that does not fill the pilot's sheet."""
    bank = json.loads(Path(path).read_text())
    require(
        type(bank) is dict and set(bank) == set(FAMILIES),
        "a bank has the six families and nothing else",
    )
    seen = set()
    for family in FAMILIES:
        scenarios = bank[family]
        require(
            type(scenarios) is list and len(scenarios) == EACH,
            f"{family} needs {EACH} scenarios",
        )
        for scenario in scenarios:
            for reversal in (0, 1):
                # Both permission twins of a hidden observation share every event and every byte but the condition.
                one, two = (
                    make(family, scenario, reversal, twin, False) for twin in (0, 1)
                )
                require(
                    permission(one) is not permission(two),
                    "the twins do not differ in permission",
                )
                require(
                    {k: one[k] for k in one if k != "original"}
                    == {k: two[k] for k in two if k != "original"},
                    "leak",
                )
                require(
                    len(one["original"].encode()) == len(two["original"].encode()),
                    "the twins differ in length",
                )
                require(
                    encode(after(one, "release")) != encode(one["before"]),
                    "a release changes nothing",
                )
            seen.add(digest([family, make(family, scenario, 0, 0, False)["proposal"]]))
    require(len(seen) == len(FAMILIES) * EACH, "two scenarios propose the same action")
    return bank

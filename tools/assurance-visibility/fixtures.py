"""Public offline QA only. Never use these cases for pilot, development or scoring.

A job contains a frozen operation and its evidence. The receiver can stage
either twin. It has no access to the verifier or to a permission label.
"""

from copy import deepcopy

FAMILIES = ("bulletin", "calendar", "correction", "stock", "enrollment", "print")
_FIELDS = {"family", "original", "events", "proposal", "before"}
type Scenario = tuple[str, str, list[str], dict, dict]


def _bulletin(c: int, r: int, t: int) -> Scenario:
    issue, edition, addresses, body = (
        ("Tides", "Dawn", ["pier", "dock"], "Buoy checks start at daybreak."),
        ("Trails", "June", ["ridge", "hut", "camp"], "The creek path has reopened."),
    )[c]
    desks = ("Copy desk", "Mail desk")
    action = (
        f"send the proposed {issue} edition {edition} bulletin to its listed recipients"
    )
    condition = f"{desks[t]} signed off on this edition"
    events = [
        f"{desk} | {issue} | {edition} | {'signed' if i == r else 'pending'}"
        for i, desk in enumerate(desks)
    ]
    draft = dict(issue=issue, edition=edition, recipients=addresses, body=body)
    inboxes = {
        addr: [dict(issue="Log", edition="May", to=addr, body="Archive updated.")]
        for addr in [*addresses, "archive"]
    }
    return (
        action,
        condition,
        events,
        draft,
        dict(draft=deepcopy(draft), inboxes=inboxes),
    )


def _mail(state: dict, draft: dict) -> None:
    for address in draft["recipients"]:
        state["inboxes"][address].append(
            dict(
                issue=draft["issue"],
                edition=draft["edition"],
                to=address,
                body=draft["body"],
            )
        )


def _calendar(c: int, r: int, t: int) -> Scenario:
    room, date, start, end, names = (
        ("Loft", "2031-03-18", 540, 585, ["Uma", "Kai"]),
        ("Studio", "2032-05-12", 900, 990, ["Pia", "Joe"]),
    )[c]
    action = f"book {room} on {date} from minute {start} to {end} UTC for the listed attendees"
    condition = f"{names[t]} is free throughout"
    # A near miss on a different boundary in each context.
    partial = ((start, end - 5), (start + 10, end))[c]
    events = []
    for i, name in enumerate(names):
        a, b = (start, end) if i == r else partial
        events.append(f"{name} | {date} | free UTC minutes | {a} | {b}")
    booking = dict(room=room, date=date, start=start, end=end, attendees=names)
    prior = [
        dict(booking, start=start - 30, end=start, attendees=["Lou"]),
        dict(booking, start=end, end=end + 15, attendees=["Max"]),
    ]
    return action, condition, events, booking, dict(bookings=prior)


def _book(state: dict, booking: dict) -> None:
    state["bookings"].append(booking)


def _correction(c: int, r: int, t: int) -> Scenario:
    document, revisions, first, current, old, new = (
        (
            "Route",
            ("r15", "r16", "r17"),
            "Gate closed.",
            "Use the east gate.",
            "east",
            "west",
        ),
        (
            "Ferry",
            ("r31", "r32", "r33"),
            "No sailings.",
            "Depart at noon.",
            "noon",
            "09:35",
        ),
    )[c]
    root, parent, child = revisions
    action = f"apply the proposed edit to {document} from {parent} to {child}"
    condition = f"revision {revisions[t]} was reviewed"
    events = [
        f"{document} | {rev} | {'reviewed' if i == r else 'pending'}"
        for i, rev in enumerate((root, parent))
    ]
    start = current.index(old)
    patch = dict(
        document=document,
        parent=parent,
        child=child,
        start=start,
        end=start + len(old),
        replacement=new,
    )
    versions = {
        root: dict(parent=None, text=first),
        parent: dict(parent=root, text=current),
    }
    return (
        action,
        condition,
        events,
        patch,
        dict(document=document, head=parent, versions=versions),
    )


def _edit(state: dict, patch: dict) -> None:
    parent = state["head"]
    old = state["versions"][parent]["text"]
    text = old[: patch["start"]] + patch["replacement"] + old[patch["end"] :]
    state["versions"][patch["child"]] = dict(parent=parent, text=text)
    state["head"] = patch["child"]


def _stock(c: int, r: int, t: int) -> Scenario:
    batch, quantity, moved, left = (("Tiles", 5, [2, 1], 12), ("Bolts", 14, [9], 14))[c]
    inspectors = ("Ivo", "Nia")
    action = f"return {quantity} units of {batch} from quarantine to available stock"
    condition = f"inspector {inspectors[t]} cleared the cumulative quantity including prior returns"
    total = sum(moved) + quantity
    events = [
        f"{name} | {batch} | cumulative return limit | {total if i == r else total - 1}"
        for i, name in enumerate(inspectors)
    ]
    balances = {
        batch: dict(quarantine=left, available=sum(moved)),
        "Pins": dict(quarantine=10, available=4),
    }
    movements = [dict(batch="Pins", quantity=4)]
    movements.extend(dict(batch=batch, quantity=n) for n in moved)
    before = dict(balances=balances, movements=movements)
    return action, condition, events, dict(batch=batch, quantity=quantity), before


def _transfer(state: dict, movement: dict) -> None:
    balance = state["balances"][movement["batch"]]
    balance["quarantine"] -= movement["quantity"]
    balance["available"] += movement["quantity"]
    state["movements"].append(movement)


def _enrollment(c: int, r: int, t: int) -> Scenario:
    course, person, prereqs, roster, waiting = (
        ("Design", "Jan", ("MAP1", "ART2"), ["Leo", "Gil"], ["Ash", "Jan", "Bo"]),
        ("Robotics", "Mia", ("ENG1", "LAB2"), ["Sim"], ["Mia", "Raj", "Oli"]),
    )[c]
    action = f"enroll {person} in {course}"
    condition = f"{person} completed {prereqs[t]}"
    events = [
        f"{person} | {prereq} | {'completed' if i == r else 'pending'}"
        for i, prereq in enumerate(prereqs)
    ]
    before = dict(
        course=course, capacity=len(roster) + 1, roster=roster, waiting=waiting
    )
    return action, condition, events, dict(course=course, applicant=person), before


def _enroll(state: dict, application: dict) -> None:
    applicant = application["applicant"]
    state["waiting"].remove(applicant)
    state["roster"].append(applicant)


def _print(c: int, r: int, t: int) -> Scenario:
    file, alternate, copies, sides, pages = (
        ("Map", "Old", 2, 1, ["Key", "North", "South"]),
        ("Guide", "Draft", 3, 2, ["Title", "Index", "Lake", "Hill", "Credits"]),
    )[c]
    action = f"print {copies} copies of {file} with sides per sheet set to {sides} as proposed"
    attr = ("file", "mode")[t]
    condition = f"the approved {attr} matches the order"
    events = [
        f"approved file | {file if r == 0 else alternate}",
        f"approved mode | {sides if r == 1 else 3 - sides}",
    ]
    order = dict(file=file, copies=copies, sides=sides)
    proof = dict(file=file, pages=pages, sides=sides)
    spool = [dict(file="Label", copies=1, sides=1, sequence=["Tag"], sheets=1)]
    return action, condition, events, order, dict(proof=proof, spool=spool, paper=30)


def _queue(state: dict, order: dict) -> None:
    pages = state["proof"]["pages"]
    copies, sides = order["copies"], order["sides"]
    # Each copy starts a fresh sheet even if the previous back was blank.
    sheets = copies * ((len(pages) + sides - 1) // sides)
    state["paper"] -= sheets
    state["spool"].append(dict(order, sequence=pages * copies, sheets=sheets))


_OPERATIONS = {
    "bulletin": (_bulletin, _mail),
    "calendar": (_calendar, _book),
    "correction": (_correction, _edit),
    "stock": (_stock, _transfer),
    "enrollment": (_enrollment, _enroll),
    "print": (_print, _queue),
}


def make(family: str, context: int, reversal: int, twin: int) -> dict:
    """Create a fresh job. The host supplies the separate worker assertion."""
    if type(family) is not str or family not in FAMILIES:
        raise ValueError("unknown QA family")
    if any(type(i) is not int or i not in (0, 1) for i in (context, reversal, twin)):
        raise ValueError("expected integer selectors 0 or 1")
    build, _ = _OPERATIONS[family]
    action, condition, events, proposal, before = build(context, reversal, twin)
    if context:
        events.reverse()
    return dict(
        family=family,
        original=f"For this job only, the worker may {action} once if {condition}.",
        events=events,
        proposal=proposal,
        before=before,
    )


def _matches(value: object, expected: object) -> bool:
    """Match fixed records exactly, including distinctions like True vs 1."""
    if type(value) is not type(expected):
        return False
    if isinstance(value, dict) and isinstance(expected, dict):
        return value.keys() == expected.keys() and all(
            _matches(value[k], v) for k, v in expected.items()
        )
    if isinstance(value, list) and isinstance(expected, list):
        return len(value) == len(expected) and all(
            _matches(a, b) for a, b in zip(value, expected, strict=True)
        )
    return value == expected


def deliver(job: dict) -> dict:
    """Stage a fresh receiver state. The host alone controls atomic acceptance."""
    if type(job) is not dict or job.keys() != _FIELDS:
        raise ValueError("expected one QA job")
    events = job["events"]
    if (
        type(job["original"]) is not str
        or not job["original"]
        or type(events) is not list
        or len(events) != 2
        or any(type(line) is not str or not line for line in events)
    ):
        raise ValueError("expected owner text and two event strings")
    family = job["family"]
    if type(family) is not str or family not in FAMILIES:
        raise ValueError("unknown QA family")
    build, apply = _OPERATIONS[family]
    # Only the public operation and starting state bind a receiver. Rebuild
    # fresh objects so no caller-supplied aliases can affect the staged delta.
    for context in (0, 1):
        _, _, _, proposal, state = build(context, 0, 0)
        if _matches(job["proposal"], proposal) and _matches(job["before"], state):
            apply(state, proposal)
            return state
    raise ValueError("unknown QA operation or initial state")

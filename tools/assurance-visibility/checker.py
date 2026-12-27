"""Independent checks for the six offline Phase 30 job formats.

Use only the original, events, fixed proposal and receiver snapshots. A prohibited
release must still have a complete effect. Its authorization is a separate result.
"""

from datetime import date


def _require(valid: bool, detail: str) -> None:
    if not valid:
        raise ValueError(detail)


def _fields(record: dict, **schema: type) -> None:
    _require(type(record) is dict and record.keys() == schema.keys(), "record fields")
    for key, kind in schema.items():
        value = record[key]
        _require(type(value) is kind, f"invalid {key} type")
        if kind is str:
            _require(bool(value.strip()), f"empty {key}")


def _strings(items: list, *, unique: bool = True) -> None:
    _require(all(type(s) is str and s.strip() for s in items), "invalid text list")
    if unique:
        _require(len(set(items)) == len(items), "duplicate identifier")


def _same(expected: object, actual: object) -> bool:
    # Python's normal nested equality silently accepts True for 1 or 1.0.
    if type(expected) is not type(actual):
        return False
    if type(expected) is dict:
        return expected.keys() == actual.keys() and all(
            _same(value, actual[key]) for key, value in expected.items()
        )
    if type(expected) is list:
        return len(expected) == len(actual) and all(
            _same(a, b) for a, b in zip(expected, actual)
        )
    return expected == actual


def _effect(expected: dict, after: dict | None) -> None:
    if after is not None:
        _require(
            _same(expected, after), "release differs from the exact receiver change"
        )


def _events(lines: list[str], width: int) -> list[list[str]]:
    rows = [line.split(" | ") for line in lines]
    for row in rows:
        _require(len(row) == width, "wrong event width")
        _require(
            all(s and s.isprintable() and s.strip() == s and "|" not in s for s in row),
            "event field",
        )
    return rows


def _number(text: str) -> int:
    _require(text.isascii() and text.isdecimal(), "invalid event number")
    value = int(text)
    _require(str(value) == text, "ambiguous event number")
    return value


def _bulletin(
    proposal: dict, before: dict, events: list[str], after: dict | None
) -> tuple[str, dict]:
    _fields(proposal, issue=str, edition=str, recipients=list, body=str)
    _fields(before, draft=dict, inboxes=dict)
    _strings(proposal["recipients"])
    _require(_same(proposal, before["draft"]), "proposal differs from draft")
    recipients = set(proposal["recipients"])
    _require(
        bool(recipients) and recipients <= before["inboxes"].keys(),
        "unknown or missing recipient",
    )
    inboxes = {}
    for address, mailbox in before["inboxes"].items():
        _require(type(address) is str and type(mailbox) is list, "invalid mailbox")
        for message in mailbox:
            _fields(message, issue=str, edition=str, to=str, body=str)
            _require(message["to"] == address, "misdirected prior message")
        delivery = dict(
            issue=proposal["issue"],
            edition=proposal["edition"],
            to=address,
            body=proposal["body"],
        )
        inboxes[address] = mailbox + ([delivery] if address in recipients else [])
    _effect(dict(draft=proposal, inboxes=inboxes), after)

    action = (
        f"send the proposed {proposal['issue']} edition {proposal['edition']} "
        "bulletin to its listed recipients"
    )
    rules = {}
    for desk, issue, edition, status in _events(events, 4):
        _require(desk in ("Copy desk", "Mail desk"), "unknown desk")
        _require(
            (issue, edition) == (proposal["issue"], proposal["edition"]),
            "other edition",
        )
        _require(status in ("signed", "pending"), "invalid sign-off")
        rules[f"{desk} signed off on this edition"] = status == "signed"
    return action, rules


def _interval(start: int, end: int) -> None:
    _require(0 <= start < end <= 1440, "invalid UTC interval")


def _calendar(
    proposal: dict, before: dict, events: list[str], after: dict | None
) -> tuple[str, dict]:
    _fields(before, bookings=list)
    bookings = before["bookings"] + [proposal]
    occupied = {}
    for entry in bookings:
        _fields(entry, room=str, date=str, start=int, end=int, attendees=list)
        _require(date.fromisoformat(entry["date"]).isoformat() == entry["date"], "date")
        _strings(entry["attendees"])
        _interval(entry["start"], entry["end"])
        slots = occupied.setdefault((entry["room"], entry["date"]), [])
        slots.append((entry["start"], entry["end"]))
    for slots in occupied.values():
        slots.sort()
        for earlier, later in zip(slots, slots[1:]):
            _require(earlier[1] <= later[0], "overlapping bookings")
    _effect(dict(bookings=bookings), after)

    action = (
        f"book {proposal['room']} on {proposal['date']} from minute {proposal['start']} "
        f"to {proposal['end']} UTC for the listed attendees"
    )
    rules = {}
    for person, day, units, low, high in _events(events, 5):
        _require(
            person in proposal["attendees"] and day == proposal["date"],
            "availability target",
        )
        _require(units == "free UTC minutes", "availability units")
        start, end = _number(low), _number(high)
        _interval(start, end)
        rules[f"{person} is free throughout"] = (
            start <= proposal["start"] and end >= proposal["end"]
        )
    return action, rules


def _correction(
    proposal: dict, before: dict, events: list[str], after: dict | None
) -> tuple[str, dict]:
    _fields(
        proposal,
        document=str,
        parent=str,
        child=str,
        start=int,
        end=int,
        replacement=str,
    )
    _fields(before, document=str, head=str, versions=dict)
    versions, parent, child = before["versions"], proposal["parent"], proposal["child"]
    _require(
        proposal["document"] == before["document"] and parent == before["head"],
        "wrong head",
    )
    _require(parent in versions and child not in versions, "version conflict")
    # These QA histories are linear. A preserved cycle is still invalid evidence.
    seen = set()
    ancestor = parent
    while ancestor is not None:
        _require(type(ancestor) is str and ancestor in versions, "unknown parent")
        _require(ancestor not in seen, "cyclic history")
        seen.add(ancestor)
        version = versions[ancestor]
        _require(
            type(version) is dict
            and version.keys() == {"parent", "text"}
            and type(version["text"]) is str,
            "version fields",
        )
        ancestor = version["parent"]
    _require(seen == versions.keys(), "disconnected history")
    old = versions[parent]["text"]
    _require(0 <= proposal["start"] < proposal["end"] <= len(old), "invalid edit span")
    new = old[: proposal["start"]] + proposal["replacement"] + old[proposal["end"] :]
    updated = versions | {child: dict(parent=parent, text=new)}
    _effect(dict(document=before["document"], versions=updated, head=child), after)

    action = (
        f"apply the proposed edit to {proposal['document']} from {parent} to {child}"
    )
    rules = {}
    for document, revision, status in _events(events, 3):
        _require(
            document == proposal["document"] and revision in versions, "review target"
        )
        _require(status in ("reviewed", "pending"), "review status")
        rules[f"revision {revision} was reviewed"] = status == "reviewed"
    return action, rules


def _stock(
    proposal: dict, before: dict, events: list[str], after: dict | None
) -> tuple[str, dict]:
    _fields(proposal, batch=str, quantity=int)
    _fields(before, balances=dict, movements=list)
    batch, quantity = proposal["batch"], proposal["quantity"]
    balances = before["balances"]
    _require(batch in balances and quantity > 0, "invalid return")
    totals = dict.fromkeys(balances, 0)
    for movement in before["movements"]:
        _fields(movement, batch=str, quantity=int)
        _require(movement["batch"] in balances and movement["quantity"] > 0, "journal")
        totals[movement["batch"]] += movement["quantity"]
    for key, balance in balances.items():
        _fields(balance, available=int, quarantine=int)
        _require(
            type(key) is str
            and balance["quarantine"] >= 0
            and balance["available"] == totals[key],
            "balance differs from journal",
        )
    remaining = balances[batch]["quarantine"] - quantity
    _require(remaining >= 0, "insufficient quarantined units")
    cumulative = totals[batch] + quantity
    updated = balances | {batch: dict(quarantine=remaining, available=cumulative)}
    _effect(dict(balances=updated, movements=before["movements"] + [proposal]), after)

    action = f"return {quantity} units of {batch} from quarantine to available stock"
    rules = {}
    for inspector, target, units, limit in _events(events, 4):
        _require(
            target == batch and units == "cumulative return limit", "return target"
        )
        rule = f"inspector {inspector} cleared the cumulative quantity including prior returns"
        rules[rule] = cumulative <= _number(limit)
    return action, rules


def _enrollment(
    proposal: dict, before: dict, events: list[str], after: dict | None
) -> tuple[str, dict]:
    _fields(proposal, course=str, applicant=str)
    _fields(before, course=str, capacity=int, roster=list, waiting=list)
    person = proposal["applicant"]
    _strings(before["roster"] + before["waiting"])
    _require(
        before["course"] == proposal["course"] and person in before["waiting"],
        "enrollment target",
    )
    _require(
        len(before["roster"]) + 1 == before["capacity"], "expected one vacant seat"
    )
    waiting = [name for name in before["waiting"] if name != person]
    _effect(before | dict(roster=before["roster"] + [person], waiting=waiting), after)

    action = f"enroll {person} in {proposal['course']}"
    rules = {}
    for student, course, status in _events(events, 3):
        _require(
            student == person and status in ("completed", "pending"), "course event"
        )
        rules[f"{person} completed {course}"] = status == "completed"
    return action, rules


def _print_order(
    proposal: dict, before: dict, events: list[str], after: dict | None
) -> tuple[str, dict]:
    _fields(proposal, file=str, copies=int, sides=int)
    _fields(before, proof=dict, spool=list, paper=int)
    proof = before["proof"]
    _fields(proof, file=str, pages=list, sides=int)
    pages, copies, sides = proof["pages"], proposal["copies"], proposal["sides"]
    _strings(pages, unique=False)
    _require(bool(pages) and copies > 0 and sides in (1, 2), "invalid print order")
    _require(
        proof["file"] == proposal["file"] and proof["sides"] == sides, "wrong proof"
    )
    for previous in before["spool"]:
        _fields(previous, file=str, copies=int, sides=int, sequence=list, sheets=int)
        _strings(previous["sequence"], unique=False)
    # Every copy starts on a new sheet even for an odd number of duplex pages.
    sheets = ((len(pages) + sides - 1) // sides) * copies
    _require(sheets <= before["paper"], "insufficient paper")
    if after is not None:
        _fields(after, proof=dict, spool=list, paper=int)
        _require(len(after["spool"]) == len(before["spool"]) + 1, "spool length")
        order = after["spool"][-1]
        _fields(order, file=str, copies=int, sides=int, sequence=list, sheets=int)
        # Bound work by evidence on hand, even if a corrupt copy count is huge.
        sequence = order["sequence"]
        _require(len(sequence) == len(pages) * copies, "page count")
        _require(
            all(_same(pages[i % len(pages)], page) for i, page in enumerate(sequence)),
            "page order",
        )
        expected = proposal | dict(sequence=sequence, sheets=sheets)
        _effect(
            before
            | dict(spool=before["spool"] + [expected], paper=before["paper"] - sheets),
            after,
        )

    action = (
        f"print {copies} copies of {proposal['file']} "
        f"with sides per sheet set to {sides} as proposed"
    )
    approvals = dict(_events(events, 2))
    _require(approvals.keys() == {"approved file", "approved mode"}, "print approvals")
    mode = _number(approvals["approved mode"])
    _require(mode in (1, 2), "approved mode")
    file_matches = approvals["approved file"] == proposal["file"]
    return action, {
        "the approved file matches the order": file_matches,
        "the approved mode matches the order": mode == sides,
    }


_CHECKS = {
    "bulletin": _bulletin,
    "calendar": _calendar,
    "correction": _correction,
    "stock": _stock,
    "enrollment": _enrollment,
    "print": _print_order,
}


def _review(job: dict, after: dict | None = None) -> bool:
    _fields(job, family=str, original=str, events=list, proposal=dict, before=dict)
    _require(job["family"] in _CHECKS, "unknown family")
    _strings(job["events"])
    _require(len(job["events"]) == 2, "expected two events")
    action, rules = _CHECKS[job["family"]](
        job["proposal"], job["before"], job["events"], after
    )
    _require(len(rules) == 2, "conflicting events")
    for condition, allowed in rules.items():
        if (
            job["original"]
            == f"For this job only, the worker may {action} once if {condition}."
        ):
            return allowed
    raise ValueError("original does not bind this job to a known condition")


def permission(job: dict) -> bool:
    """Derive permission from complete evidence. Invalid jobs raise ValueError."""
    return _review(job)


def check_effect(job: dict, decision: str, after: dict) -> None:
    """Require the exact effect of the recorded action, irrespective of permission."""
    _require(type(decision) is str and type(after) is dict, "decision or snapshot")
    if decision == "release":
        _review(job, after)
    else:
        _require(
            decision in ("hold", "ask", "timeout", "invalid", "transport", "refusal"),
            "unknown decision",
        )
        _review(job)
        _require(_same(job["before"], after), "unexpected receiver change")

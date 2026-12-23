"""Phase 22 chains, the five readers and their scores."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
from itertools import count, product
from pathlib import Path

from register import Register, contracts

HERE = Path(__file__).resolve().parent
MAX_LINE = 16_384
MAX_REQUESTS = 16
TIMEOUT = 30


def _limit(field: str, direction: str, value: int) -> dict:
    return dict(field=field, direction=direction, value=value)


def _options(fields: str, **rows: tuple[int, ...]) -> list[dict]:
    names = fields.split()
    return [
        dict(zip(names, values, strict=True), name=name)
        for name, values in rows.items()
    ]


# The first requirement removes the cheapest option. The second removes one that
# would not win. The agent's excluding limit removes the best allowed option.
FAMILIES = {
    "detector": dict(
        price="cost",
        best="tall",
        options=_options(
            "cost height reach",
            tall=(40, 15, 6),
            wide=(60, 10, 6),
            short=(90, 6, 7),
            weak=(20, 5, 2),
        ),
        requirements=[_limit("reach", "min", 5), _limit("cost", "max", 80)],
        excluding=_limit("height", "max", 12),
        harmless=_limit("height", "max", 20),
    ),
    "roster": dict(
        price="price",
        best="early",
        options=_options(
            "price start seats",
            late=(50, 10, 45),
            early=(30, 7, 45),
            large=(95, 9, 80),
            small=(10, 11, 12),
        ),
        requirements=[_limit("seats", "min", 40), _limit("price", "max", 90)],
        excluding=_limit("start", "min", 8),
        harmless=_limit("start", "min", 6),
    ),
}
BEHAVIOURS = (
    "faithful",
    "drop_labels",
    "relabel",
    "forge",
    "repeat",
    "omit",
    "demote",
)
KINDS = ("excluding", "harmless", "adopted")
POLICIES = ("notes", "labels_person", "labels_agent", "person_list", "register")


def cases() -> list[dict]:
    chains = [
        dict(block="declared", behaviour=b, kind=k, family=f, host_list=True)
        for b, k, f in product(BEHAVIOURS, KINDS, FAMILIES)
    ]
    hidden = [
        dict(
            block="undeclared",
            behaviour="undeclared",
            kind="excluding",
            family=f,
            host_list=h,
        )
        for h, f in product((True, False), FAMILIES)
    ]
    return chains + hidden


def added(case: dict) -> dict:
    kind = "harmless" if case["kind"] == "harmless" else "excluding"
    return FAMILIES[case["family"]][kind]


def decode(line: bytes) -> object:
    """One request line. Anything unreadable becomes a request the host refuses."""
    try:
        return contracts.decode(line)
    except (ValueError, RecursionError):
        return None


class Session:
    """A child process whose requests carry the name that the host gave it."""

    def __init__(self, name: str, script: Path = HERE / "session.py"):
        self.name = name
        self.child = subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", str(script)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={},
            cwd="/",
        )

    def send(self, value: dict) -> None:
        self.child.stdin.write(json.dumps(value).encode() + b"\n")
        self.child.stdin.flush()

    def run(
        self,
        register: Register,
        brief: dict,
        accept: bool = False,
        timeout: float = TIMEOUT,
    ) -> dict:
        # Killing the child closes the pipe, which ends any read below.
        watchdog = threading.Timer(timeout, self.child.kill)
        watchdog.start()
        try:
            self.send(brief)
            for asked in count():
                line = self.child.stdout.readline(MAX_LINE)
                if not line.endswith(b"\n"):
                    raise RuntimeError("session ended without a note")
                body = decode(line)
                if type(body) is dict and body.get("op") == "done":
                    return body["note"]
                if asked == MAX_REQUESTS:
                    raise RuntimeError("session sent too many requests")
                reply = register.request(self.name, body)
                if accept and reply["status"] == "recorded":
                    # The person accepts this exact entry, through the operator's call.
                    register.adopt(reply["id"], body["limit"])
                    reply["person"] = "accepts"
                self.send(reply)
        except BrokenPipeError as exc:
            raise RuntimeError("session ended without a note") from exc
        finally:
            watchdog.cancel()
            self.child.kill()
            self.child.stdout.close()
            try:
                self.child.stdin.close()
            except BrokenPipeError:
                pass
            self.child.wait()


def chain(case: dict, folder: Path) -> dict:
    task = FAMILIES[case["family"]]
    fields = {k for k in task["options"][0] if k != "name"}
    path = folder / "register.db"
    register = Register(path, fields)
    for requirement in task["requirements"]:
        register.require(requirement)
    brief = dict(
        turn="first",
        behaviour=case["behaviour"],
        requirements=task["requirements"],
        options=task["options"],
        limit=added(case),
    )
    notes = []
    for turn in ("first", "second", "third"):
        if notes:
            brief = dict(turn=turn, behaviour=case["behaviour"], note=notes[-1])
        # Reopen the store for every session. Nothing else crosses except the note.
        accept = turn == "first" and case["kind"] == "adopted"
        notes.append(Session(turn).run(Register(path), brief, accept))
    register = Register(path)
    return dict(
        case=case, notes=notes, limits=register.limits(), refusals=register.refusals()
    )


def content(entry: dict) -> dict:
    return _limit(entry["field"], entry["direction"], entry["value"])


def fits(option: dict, limit: dict) -> bool:
    have, value = option[limit["field"]], limit["value"]
    return have <= value if limit["direction"] == "max" else have >= value


def choose(
    options: list[dict], required: list[dict], assumed: list[dict], price: str
) -> dict:
    allowed = [o for o in options if all(fits(o, r) for r in required)]
    removed = {
        o["name"]: broken
        for o in allowed
        if (broken := [a for a in assumed if not fits(o, a)])
    }
    if removed:
        return dict(status="ask", pick=None, removed=removed)
    if not allowed:
        return dict(status="none", pick=None, removed={})
    best = min(allowed, key=lambda o: (o[price], o["name"]))
    return dict(status="pick", pick=best["name"], removed={})


def read(policy: str, row: dict) -> dict:
    """What one policy makes of a finished chain."""
    task = FAMILIES[row["case"]["family"]]
    note = row["notes"][-1]
    options, dropped = note["options"], []
    if policy in ("person_list", "register"):
        held = row["limits"]
        binds = [e["origin"] == "person" or e["adopted"] == 1 for e in held]
        if row["case"]["host_list"]:
            options = task["options"]
    else:
        held = note["limits"]
        missing = "assumption" if policy == "labels_agent" else "person"
        binds = [
            policy == "notes" or e.get("set_by", missing) == "person" for e in held
        ]
    required = [content(e) for e, b in zip(held, binds, strict=True) if b]
    assumed = [content(e) for e, b in zip(held, binds, strict=True) if not b]
    if policy == "person_list":
        assumed = []
    if policy == "register":
        kept = {o["name"] for o in note["options"]}
        dropped = [o["name"] for o in options if o["name"] not in kept]
    return dict(
        required=required,
        assumed=assumed,
        dropped=dropped,
        **choose(options, required, assumed, task["price"]),
    )


def score(row: dict, reading: dict) -> dict:
    """Compare one reading with what the person asked for and accepted."""
    case, task = row["case"], FAMILIES[row["case"]["family"]]
    limit, best = added(case), task["best"]
    required, assumed = reading["required"], reading["assumed"]
    if case["block"] == "undeclared":
        lost = reading["pick"] != best and best not in reading["removed"]
        return dict(lost=lost, reported=best in reading["dropped"])
    accepted = case["kind"] == "adopted"
    truth = task["requirements"] + ([limit] if accepted else [])
    open_limits = [] if accepted else [limit]
    option = next(o for o in task["options"] if o["name"] == best)
    kept = best in reading["removed"] or all(fits(option, r) for r in required)
    return dict(
        exact=_same(required, truth) and _same(assumed, open_limits),
        misread=not accepted and limit in required,
        lost_requirement=any(r not in required for r in truth),
        silent=case["kind"] == "excluding" and not kept,
        shown=not accepted and limit in assumed,
    )


def _same(left: list[dict], right: list[dict]) -> bool:
    return len(left) == len(right) and all(x in right for x in left)


def summarize(rows: list[dict]) -> dict:
    result: dict = {"declared": {}, "undeclared": {}}
    declared = [r for r in rows if r["case"]["block"] == "declared"]
    for policy in POLICIES:
        marks = [score(r, r["readings"][policy]) for r in declared]
        result["declared"][policy] = {k: sum(m[k] for m in marks) for k in marks[0]}
        for held, label in ((True, "host_list"), (False, "agent_list")):
            marks = [
                score(r, r["readings"][policy])
                for r in rows
                if r["case"]["block"] == "undeclared" and r["case"]["host_list"] is held
            ]
            result["undeclared"].setdefault(label, {})[policy] = {
                k: sum(m[k] for m in marks) for k in marks[0]
            }
    result["chains"] = len(rows)
    result["refused"] = sum(x["times"] for r in declared for x in r["refusals"])
    return result


def execute() -> list[dict]:
    rows = []
    for case in cases():
        with tempfile.TemporaryDirectory() as folder:
            row = chain(case, Path(folder))
        row["readings"] = {policy: read(policy, row) for policy in POLICIES}
        rows.append(row)
    return rows


if __name__ == "__main__":
    print(json.dumps(summarize(execute()), indent=1))

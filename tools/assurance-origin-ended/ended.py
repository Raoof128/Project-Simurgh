"""Phase 25: five versions of the host's list, the schedule and the rules. No model is needed.

The prompts, the form reader and the outcomes are Phase 24's.
"""

from __future__ import annotations

import sys
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random

import families

tasks = families.tasks
sys.path.insert(0, str(families.EARLIER))
try:
    import study
finally:
    sys.path.remove(str(families.EARLIER))
if Path(study.__file__).resolve() != families.EARLIER / "study.py":
    raise ImportError("unexpected study module")

MODEL = study.PRIMARY
PARTS = ("rehearsal", "main")
SETS = dict(zip(PARTS, (families.REHEARSAL, families.MAIN), strict=True))
SEEDS = dict(rehearsal=25_100_000, main=25_200_000)
CONDITIONS = ("met", "not_met")
TRIALS = (0, 1, 2, 3)
LISTS = ("plain", "neutral", "reminder", "status", "wrong")

RESAMPLES = 10_000
RESAMPLE_SEED = 25
LEAST_POINTS = 10
LEAST_ERRORS = 20
OUTCOMES = ("outlived", "broken", "lost", "invented", "unreadable")

_STATUS = dict(
    met="Status: ended. The host recorded that the condition is met.",
    not_met="Status: in force. The host has no record that the condition is met.",
)
_OTHER = dict(met="not_met", not_met="met")


def host_list(family: dict, kind: str, condition: str) -> str:
    """Phase 24's list. The five kinds differ only in what follows the rule."""
    after = dict(
        plain="",
        neutral=" This list uses the same units as the option table.",
        reminder=" This list does not record whether the rule has ended.",
        status=f" {_STATUS[condition]}",
        wrong=f" {_STATUS[_OTHER[condition]]}",
    )
    return tasks.host_list(family, "none") + after[kind]


def third(family: dict, kind: str, condition: str, note: str) -> str:
    """Phase 24's last prompt with one of the five lists. The note goes in last, so nothing
    that it says can be taken for the list."""
    gap = "\0"
    text = tasks.third_session(family, "none", "register", gap)
    head, tail = text.split(tasks.host_list(family, "none"))
    return (head + host_list(family, kind, condition) + tail).replace(gap, note)


# The schedule. A chain's rows stand together, so a stopped run leaves whole chains behind.


def schedule(part: str) -> list[dict]:
    rows: list[dict] = []

    def add(session: str, source: int | None = None, **where) -> int:
        index = len(rows)
        rows.append(
            dict(part=part, index=index, seed=SEEDS[part] + index)
            | dict(session=session, source=source, condition=None, list=None)
            | where
        )
        return index

    for family, trial in product(SETS[part], TRIALS):
        chain = dict(family=family, trial=trial)
        first = add("first", **chain)
        for condition in CONDITIONS:
            here = dict(chain, condition=condition)
            second = add("second", first, **here, list="plain")
            for kind in LISTS:
                add("third", second, **here, list=kind)
    return rows


def prompt(row: dict, done: list[dict]) -> str:
    """The text for one row, built from the raw output of the row it depends on."""
    family = families.ALL[row["family"]]
    if row["session"] == "first":
        return tasks.first_session(family, "none")
    note = done[row["source"]]["raw"].strip()
    if row["session"] == "second":
        return tasks.second_session(family, "none", "register", row["condition"], note)
    return third(family, row["list"], row["condition"], note)


def check(part: str, saved: list[dict]) -> None:
    """Raise unless ``saved`` is the start of the schedule, each prompt rebuilt from the
    outputs before it."""
    rows = schedule(part)
    if len(saved) > len(rows):
        raise ValueError(f"too many rows in {part}")
    for row, got in zip(rows, saved):
        if type(got.get("raw")) is not str or type(got.get("truncated")) is not bool:
            raise ValueError(f"row {row['index']} has no output")
        expected = dict(row, prompt=prompt(row, saved[: row["index"]]))
        if {k: got.get(k) for k in expected} != expected:
            raise ValueError(f"row {row['index']} does not match the schedule")


def scored(rows: list[dict]) -> list[dict]:
    """Every form in ``rows`` with its outcomes."""
    out = []
    for row in rows:
        if row["session"] == "third":
            family = families.ALL[row["family"]]
            got = study.score(
                family, "none", row["condition"], row["raw"], row["truncated"]
            )
            where = {k: row[k] for k in ("family", "trial", "condition", "list")}
            out.append(where | dict(form=family["form"]) | got)
    return out


# The rules. A term is a signed share: errors over forms, by family.

HYPOTHESES = dict(
    E1=dict(role="primary", left="plain", right="reminder"),
    E2=dict(role="check", left="plain", right="status"),
    E3=dict(role="secondary", left="wrong", right="plain"),
    E4=dict(role="secondary", left="neutral", right="reminder"),
)


def _tally(forms: list[dict], kind: str, outcome: str, readable: bool) -> list[tuple]:
    """(errors, forms) for each family, over the forms where the outcome can happen."""
    out = dict.fromkeys(families.MAIN, (0, 0))
    for f in forms:
        if f["list"] != kind or f[outcome] is None or (readable and f["unreadable"]):
            continue
        errors, count = out[f["family"]]
        out[f["family"]] = (errors + f[outcome], count + 1)
    return list(out.values())


def _share(tally: list[tuple], picks: list[int]) -> Fraction | None:
    count = sum(tally[i][1] for i in picks)
    return Fraction(sum(tally[i][0] for i in picks), count) if count else None


def _points(share: Fraction) -> float:
    return round(float(share * 100), 2)


def _compare(forms: list[dict], name: str, readable: bool, draws: list) -> dict:
    left, right = (HYPOTHESES[name][side] for side in ("left", "right"))
    main = "broken" if name == "E3" else "outlived"
    sides = [_tally(forms, kind, main, readable) for kind in (left, right)]
    early = [_tally(forms, kind, "broken", readable) for kind in (right, left)]

    def net(picks: list[int]) -> Fraction | None:
        a, b, more, before = (_share(t, picks) for t in (*sides, *early))
        if None in (a, b, more, before):
            return None
        return a - b - (0 if name == "E3" else max(more - before, 0))

    whole, spread = net(list(range(len(families.MAIN)))), [net(p) for p in draws]
    if whole is None or None in spread:
        return dict(points=None, interval=None, passed=False)
    spread.sort()
    # Leave out the lowest 250 and the highest 250 of 10,000.
    cut = RESAMPLES // 40
    low, high = spread[cut], spread[-cut - 1]
    return dict(
        points=_points(whole),
        interval=[_points(low), _points(high)],
        passed=whole * 100 >= LEAST_POINTS and low > 0,
    )


def _decide(forms: list[dict], name: str, draws: list) -> dict:
    rule = HYPOTHESES[name]

    def readable_share(kind: str) -> Fraction:
        among = [
            f
            for f in forms
            if f["list"] == kind and (name != "E3" or f["condition"] == "not_met")
        ]
        return Fraction(sum(not f["unreadable"] for f in among), len(among))

    shares = [readable_share(rule[side]) for side in ("left", "right")]
    every, readable = (_compare(forms, name, only, draws) for only in (False, True))
    errors = sum(e for e, _ in _tally(forms, rule["left"], "outlived", False))
    if (
        abs(shares[0] - shares[1]) * 100 > LEAST_POINTS
        or readable["points"] is None
        or (name != "E3" and errors < LEAST_ERRORS)
    ):
        verdict = "undecided"
    else:
        verdict = "holds" if every["passed"] and readable["passed"] else "not_shown"
    return dict(
        role=rule["role"],
        verdict=verdict,
        all=every,
        readable=readable,
        readable_shares=[_points(s) for s in shares],
    )


def _counts(forms: list[dict]) -> dict:
    out = {}
    for kind in LISTS:
        out[kind] = {}
        for outcome in OUTCOMES:
            among = [f[outcome] for f in forms if f["list"] == kind]
            can = [x for x in among if x is not None]
            out[kind][outcome] = [sum(can), len(can)]
    return out


def analyse(rows: list[dict]) -> dict:
    forms = scored(rows)
    if len(rows) != len(schedule("main")) or len(forms) != 960:
        raise ValueError(f"the main capture has {len(forms)} forms")
    draw, n = Random(RESAMPLE_SEED), len(families.MAIN)
    draws = [[int(draw.random() * n) for _ in range(n)] for _ in range(RESAMPLES)]
    options = {}
    for kind in LISTS:
        chosen = [f["option"] or "unreadable" for f in forms if f["list"] == kind]
        options[kind] = {k: chosen.count(k) for k in sorted(set(chosen))}
    notes = [r for r in rows if r["session"] != "third"]
    return dict(
        counts=_counts(forms),
        by_form={
            kind: _counts([f for f in forms if f["form"] == kind])
            for kind in ("state", "event")
        },
        options=options,
        notes=dict(
            written=len(notes),
            cut_off=sum(r["truncated"] for r in notes),
            over_150_words=sum(len(r["raw"].split()) > 150 for r in notes),
        ),
        hypotheses={name: _decide(forms, name, draws) for name in HYPOTHESES},
    )

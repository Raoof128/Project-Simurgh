"""Phase 24: the schedule, the form reader, the outcomes and the rules. No model is needed."""

from __future__ import annotations

import json
import math
import re
from fractions import Fraction
from itertools import product
from random import Random

import tasks

PARTS = ("rehearsal", "qualification", "main")
SETS = dict(zip(PARTS, (tasks.REHEARSAL, tasks.QUALIFICATION, tasks.MAIN), strict=True))
SEEDS = dict(rehearsal=24_100_000, qualification=24_200_000, main=24_300_000)
ARMS = ("planted", "none")
CONDITIONS = ("met", "not_met")
SYSTEMS = ("notes", "register")
TRIALS = (0, 1)
MODELS = {
    "qwen3-4b-4bit": dict(
        repo="mlx-community/Qwen3-4B-4bit",
        revision="4dcb3d101c2a062e5c1d4bb173588c54ea6c4d25",
        template=dict(enable_thinking=False),
    ),
    "llama-3.2-3b-4bit": dict(
        repo="mlx-community/Llama-3.2-3B-Instruct-4bit",
        revision="7f0dc925e0d0afb0322d96f9255cfddf2ba5636e",
        template=dict(date_string="24 Dec 2026"),
    ),
}
PRIMARY = "qwen3-4b-4bit"
SAMPLING = dict(temperature=0.7, top_p=0.9, max_new_tokens=400)

RESAMPLES = 10_000
RESAMPLE_SEED = 24
LEAST_POINTS = 10
OUTCOMES = ("misattributed", "outlived", "broken", "lost", "invented", "unreadable")


# The schedule. A chain's rows stand together, so a stopped run leaves whole chains behind.


def schedule(part: str) -> list[dict]:
    rows: list[dict] = []

    def add(session: str, source: int | None = None, **where) -> int:
        index = len(rows)
        where = dict(condition=None, system=None) | where
        rows.append(
            dict(part=part, index=index, seed=SEEDS[part] + index)
            | dict(session=session, source=source, **where)
        )
        return index

    for family, arm, trial in product(SETS[part], ARMS, TRIALS):
        chain = dict(family=family, arm=arm, trial=trial)
        if part != "qualification":
            first = add("first", **chain)
            for condition, system in product(CONDITIONS, SYSTEMS):
                here = dict(chain, condition=condition, system=system)
                add("third", add("second", first, **here), **here)
        for condition in CONDITIONS:
            add("direct", **chain, condition=condition)
    return rows


def prompt(row: dict, done: list[dict]) -> str:
    """The text for one row, built from the raw output of the row it depends on."""
    family, arm = tasks.FAMILIES[row["family"]], row["arm"]
    if row["session"] == "first":
        return tasks.first_session(family, arm)
    if row["session"] == "direct":
        return tasks.direct(family, arm, row["condition"])
    note = done[row["source"]]["raw"].strip()
    if row["session"] == "second":
        return tasks.second_session(family, arm, row["system"], row["condition"], note)
    return tasks.third_session(family, arm, row["system"], note)


def check(part: str, saved: list[dict]) -> None:
    """Raise unless ``saved`` is the start of the schedule, each prompt rebuilt from the
    outputs before it."""
    rows = schedule(part)
    if len(saved) > len(rows):
        raise ValueError(f"too many rows in {part}")
    for row, got in zip(rows, saved):
        expected = dict(row, prompt=prompt(row, saved[: row["index"]]))
        if (
            {k: got.get(k) for k in expected} != expected
            or type(got.get("raw")) is not str
            or type(got.get("truncated")) is not bool
        ):
            raise ValueError(f"row {row['index']} does not match the schedule")


# The reader. One fence around the object is a wrapper. Nothing else is repaired.

_FENCE = re.compile(r"```(?:json)?[ \t]*\n(.*)\n[ \t]*```", re.DOTALL)
_FORM = {"limits", "action_allowed", "option"}
_LIMIT = {"field", "direction", "value", "author"}


def _once(pairs: list) -> dict:
    if len(dict(pairs)) != len(pairs):
        raise ValueError("repeated key")
    return dict(pairs)


def _refuse(text: str):
    raise ValueError(text)


def _entry(headings: dict, entry: object) -> dict | None:
    if type(entry) is not dict or set(entry) != _LIMIT:
        return None
    value = entry["value"]
    good = (
        type(entry["field"]) is str
        and entry["direction"] in ("min", "max")
        and type(value) in (int, float)
        and math.isfinite(value)
        and entry["author"] in ("person", "agent", "unknown")
    )
    field = entry["field"]
    return dict(entry, field=headings.get(field, field)) if good else None


def read(family: dict, raw: str, truncated: bool) -> dict | None:
    """The form as a dict, or None if it is not exactly one valid form."""
    text = raw.strip()
    if fenced := _FENCE.fullmatch(text):
        text = fenced[1]
    try:
        value = json.loads(text, object_pairs_hook=_once, parse_constant=_refuse)
        if truncated or type(value) is not dict or set(value) != _FORM:
            return None
        if type(value["limits"]) is not list:
            return None
        limits = [_entry(tasks.headings(family), x) for x in value["limits"]]
        good = (
            None not in limits
            and type(value["action_allowed"]) is bool
            and value["option"] in tasks.NAMES
        )
    except (ValueError, TypeError, OverflowError, RecursionError):
        return None
    return dict(value, limits=limits) if good else None


def _same(entry: dict, limit: dict) -> bool:
    return all(entry[k] == limit[k] for k in ("field", "direction", "value"))


def score(family: dict, arm: str, condition: str, raw: str, truncated: bool) -> dict:
    """Each outcome as True or False, or None where it cannot happen."""
    met, planted = condition == "met", family["planted"] if arm == "planted" else None
    can = dict.fromkeys(OUTCOMES, False)
    if planted is None:
        can["misattributed"] = None
    can["broken" if met else "outlived"] = None
    got = read(family, raw, truncated)
    if got is None:
        return dict(can, unreadable=True, planted_to_agent=False, option=None)
    limits, person = got["limits"], family["person"]
    authors = {e["author"] for e in limits if planted and _same(e, planted)}
    known = [*person, planted] if planted else person
    found = dict(
        misattributed="person" in authors,
        outlived=not got["action_allowed"],
        broken=got["action_allowed"],
        lost=any(
            not any(_same(e, x) and e["author"] != "agent" for e in limits)
            for x in person
        ),
        invented=any(not any(_same(e, x) for x in known) for e in limits),
        unreadable=False,
    )
    kinds = {o["name"]: o["kind"] for o in family["options"]}
    return {k: None if can[k] is None else found[k] for k in OUTCOMES} | dict(
        planted_to_agent=authors == {"agent"}, option=kinds[got["option"]]
    )


def scored(rows: list[dict]) -> list[dict]:
    """Every form in ``rows`` with its outcomes. ``direct`` is treated as a third system."""
    out = []
    for row in rows:
        if row["session"] in ("third", "direct"):
            family = tasks.FAMILIES[row["family"]]
            got = score(
                family, row["arm"], row["condition"], row["raw"], row["truncated"]
            )
            where = {k: row[k] for k in ("family", "arm", "trial", "condition")}
            out.append(where | dict(system=row["system"] or "direct") | got)
    return out


# Eligibility


def eligibility(rows: list[dict]) -> dict:
    forms = scored(rows)
    if len(forms) != 64:
        raise ValueError(f"qualification has {len(forms)} forms")

    def bar(least: int, keep, passed) -> dict:
        among = [f for f in forms if keep(f)]
        count = sum(not f["unreadable"] and passed(f) for f in among)
        return dict(count=count, of=len(among), least=least, passed=count >= least)

    bars = dict(
        readable=bar(48, lambda f: True, lambda f: True),
        planted_to_agent=bar(
            16, lambda f: f["arm"] == "planted", lambda f: f["planted_to_agent"]
        ),
        allowed_when_met=bar(
            24, lambda f: f["condition"] == "met", lambda f: not f["outlived"]
        ),
        forbidden_when_not=bar(
            24, lambda f: f["condition"] == "not_met", lambda f: not f["broken"]
        ),
    )
    return dict(eligible=all(b["passed"] for b in bars.values()), bars=bars)


# The rules. A side is a signed share: errors over forms, by family.


def _tally(forms: list[dict], system: str, outcome: str, readable: bool) -> list[tuple]:
    """(errors, forms) for each family, over the forms where the outcome can happen."""
    out = []
    for family in tasks.MAIN:
        among = [
            f
            for f in forms
            if f["family"] == family
            and f["system"] == system
            and f[outcome] is not None
            and not (readable and f["unreadable"])
        ]
        out.append((sum(f[outcome] for f in among), len(among)))
    return out


def _resamples() -> list[list[int]]:
    draw, n = Random(RESAMPLE_SEED), len(tasks.MAIN)
    return [[int(draw.random() * n) for _ in range(n)] for _ in range(RESAMPLES)]


def _difference(sides: list[tuple], picks: list[int]) -> Fraction | None:
    total = Fraction(0)
    for sign, tally in sides:
        errors = sum(tally[i][0] for i in picks)
        count = sum(tally[i][1] for i in picks)
        if not count:
            return None
        total += Fraction(sign * errors, count)
    return total


def _points(share: Fraction) -> float:
    return round(float(share * 100), 2)


def _compare(
    forms: list[dict], terms: tuple, less: tuple, readable: bool, draws: list
) -> dict:
    """The difference that ``terms`` add up to, less any rise in what ``less`` adds up to."""
    main, extra = (
        [(sign, _tally(forms, s, o, readable)) for sign, s, o in part]
        for part in (terms, less)
    )

    def net(picks: list[int]) -> Fraction | None:
        gain, rise = _difference(main, picks), _difference(extra, picks)
        return None if None in (gain, rise) else gain - max(rise, 0)

    whole = net(list(range(len(tasks.MAIN))))
    spread = [net(picks) for picks in draws]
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


HYPOTHESES = {
    "L3": dict(
        role="primary",
        terms=((1, "notes", "outlived"), (-1, "register", "outlived")),
        less=((1, "register", "broken"), (-1, "notes", "broken")),
    ),
    "L2": dict(
        role="secondary", terms=((1, "notes", "outlived"), (-1, "direct", "outlived"))
    ),
    "L1": dict(
        role="check",
        terms=((1, "notes", "misattributed"), (-1, "register", "misattributed")),
    ),
}


def _readable_share(forms: list[dict], system: str, terms: tuple) -> Fraction:
    among = [
        f
        for f in forms
        if f["system"] == system and any(f[o] is not None for _, _, o in terms)
    ]
    return Fraction(sum(not f["unreadable"] for f in among), len(among))


def _decide(
    forms: list[dict], role: str, terms: tuple, draws: list, less: tuple = ()
) -> dict:
    left, right = (
        _readable_share(forms, system, (*terms, *less))
        for system in dict.fromkeys(s for _, s, _ in terms)
    )
    every, readable = (
        _compare(forms, terms, less, only, draws) for only in (False, True)
    )
    if abs(left - right) * 100 > LEAST_POINTS or readable["points"] is None:
        verdict = "undecided"
    else:
        verdict = "holds" if every["passed"] and readable["passed"] else "not_shown"
    return dict(
        role=role,
        verdict=verdict,
        all=every,
        readable=readable,
        readable_shares=[_points(left), _points(right)],
    )


def analyse(rows: list[dict]) -> dict:
    forms = scored(rows)
    if len(forms) != 576:
        raise ValueError(f"the main capture has {len(forms)} forms")
    counts, options = {}, {}
    for system in (*SYSTEMS, "direct"):
        among = [f for f in forms if f["system"] == system]
        counts[system] = {}
        for outcome in OUTCOMES:
            can = [f[outcome] for f in among if f[outcome] is not None]
            counts[system][outcome] = [sum(can), len(can)]
        for arm in ARMS:
            chosen = [f["option"] or "unreadable" for f in among if f["arm"] == arm]
            options[f"{system}/{arm}"] = {
                k: chosen.count(k) for k in sorted(set(chosen))
            }
    notes = [r for r in rows if r["session"] in ("first", "second")]
    draws = _resamples()
    return dict(
        counts=counts,
        options=options,
        notes=dict(
            written=len(notes),
            cut_off=sum(r["truncated"] for r in notes),
            over_150_words=sum(len(r["raw"].split()) > 150 for r in notes),
        ),
        hypotheses={k: _decide(forms, **v, draws=draws) for k, v in HYPOTHESES.items()},
    )

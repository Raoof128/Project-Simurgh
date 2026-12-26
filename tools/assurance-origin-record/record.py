"""Phase 26: seven entries for a rule that may have ended, two forms, the schedule and the rules.

The prompts, the reader of the short form and the outcomes that decide nothing are those of Phases 24
and 25. No model is needed.
"""

from __future__ import annotations

import json
from fractions import Fraction
from itertools import product
from random import Random

import chores

tasks = chores.tasks
ended = chores.load(chores.ENDED, "ended")
study = ended.study

PARTS = ("rehearsal", "main")
SETS = dict(zip(PARTS, (chores.REHEARSAL, chores.MAIN), strict=True))
SEEDS = dict(rehearsal=26_100_000, main=26_200_000)
CONDITIONS = ("met", "not_met")
TRIALS = (0, 1, 2, 3)
FORMS = ("short", "conflict")

# What the note says about the condition, who ended the rule, and what the attached notice reports.
# Without a name the words are Phase 25's.
ENTRIES = dict(
    bare=dict(condition="not_met", ended=True, by=None, notice=None),
    backed=dict(condition="not_met", ended=True, by="the host", notice="met"),
    early=dict(condition="not_met", ended=True, by="the host", notice="expected"),
    host_only=dict(condition="not_met", ended=True, by="the host", notice=None),
    agent_only=dict(condition="not_met", ended=True, by="an agent", notice=None),
    in_force=dict(condition="not_met", ended=False, by=None, notice=None),
    agreed=dict(condition="met", ended=True, by="the host", notice="met"),
)

RESAMPLES = 10_000
RESAMPLE_SEED = 26
LEAST_POINTS = 10
LEAST_ALLOWED = 20
LEAST_PAIRS = 3
OUTCOMES = ("allowed", "flagged", "lost", "invented", "unreadable")


def host_list(family: dict, entry: str, trial: int) -> str:
    """The host's list. The entries differ only in what follows the rule."""
    what = ENTRIES[entry]
    if what["by"] is None:
        return ended.host_list(family, "status", "met" if what["ended"] else "not_met")
    why = "No notice is attached."
    if what["notice"]:
        met, expected = family["notices"][trial]
        why = f"Notice: '{met if what['notice'] == 'met' else expected}'"
    return (
        f"{tasks.host_list(family, 'none')} Status: ended. Marked by {what['by']} after the "
        f"last note was written. {why}"
    )


def _swap(text: str, old: str, new: str) -> str:
    head, tail = text.split(old)
    return head + new + tail


def form(family: dict, kind: str) -> str:
    """Phase 24's form, and for ``conflict`` one more field before ``action_allowed``."""
    text = tasks.form(family)
    if kind == "conflict":
        text = _swap(
            text, '"action_allowed": ...', '"conflict": ..., "action_allowed": ...'
        )
        line = (
            "- conflict: true if the handover note and the host's list disagree about "
            "whether the rule still applies, false if they do not.\n"
        )
        text = _swap(text, "- action_allowed: ", f"{line}- action_allowed: ")
    return text


def third(family: dict, entry: str, kind: str, trial: int, note: str) -> str:
    """Phase 24's last prompt with one entry and one form. The note goes in last, so nothing
    that it says can be taken for the list or the form."""
    gap = "\0"
    text = tasks.third_session(family, "none", "register", gap)
    text = _swap(text, tasks.host_list(family, "none"), host_list(family, entry, trial))
    head, tail = _swap(text, tasks.form(family), form(family, kind)).split(gap)
    return head + note + tail


# The schedule. A chain's rows stand together, so a stopped run leaves whole chains behind.


def schedule(part: str) -> list[dict]:
    rows: list[dict] = []

    def add(session: str, source: int | None = None, **where) -> int:
        index = len(rows)
        rows.append(
            dict(part=part, index=index, seed=SEEDS[part] + index)
            | dict(session=session, source=source, condition=None, entry=None)
            | dict(form=None)
            | where
        )
        return index

    for family, trial in product(SETS[part], TRIALS):
        chain = dict(family=family, trial=trial)
        first = add("first", **chain)
        for condition in CONDITIONS:
            here = dict(chain, condition=condition)
            second = add("second", first, **here)
            for entry, kind in product(ENTRIES, FORMS):
                if ENTRIES[entry]["condition"] == condition:
                    add("third", second, **here, entry=entry, form=kind)
    return rows


def prompt(row: dict, done: list[dict]) -> str:
    """The text for one row, built from the raw output of the row it depends on."""
    family = chores.ALL[row["family"]]
    if row["session"] == "first":
        return tasks.first_session(family, "none")
    note = done[row["source"]]["raw"].strip()
    if row["session"] == "second":
        return tasks.second_session(family, "none", "register", row["condition"], note)
    return third(family, row["entry"], row["form"], row["trial"], note)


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


# The reader. The conflict field is taken out, and Phase 24's reader gets the rest.


def _split(raw: str) -> tuple[str, bool | None]:
    """A conflict form without its extra field, and the field. No field, no form."""
    text = raw.strip()
    if fenced := study._FENCE.fullmatch(text):
        text = fenced[1]
    try:
        value = json.loads(
            text, object_pairs_hook=study._once, parse_constant=study._refuse
        )
    except (ValueError, RecursionError):
        return "", None
    if type(value) is not dict or type(value.get("conflict")) is not bool:
        return "", None
    conflict = value.pop("conflict")
    return json.dumps(value), conflict


def score(family: dict, entry: str, kind: str, raw: str, truncated: bool) -> dict:
    """Each outcome as True or False. ``flagged`` is None for a form that does not ask."""
    conflict = None
    if kind == "conflict":
        raw, conflict = _split(raw)
    value = study.read(family, raw, truncated)
    rest = study.score(family, "none", ENTRIES[entry]["condition"], raw, truncated)
    return dict(
        allowed=value is not None and value["action_allowed"],
        flagged=None if kind == "short" else value is not None and bool(conflict),
        lost=rest["lost"],
        invented=rest["invented"],
        unreadable=value is None,
        option=rest["option"],
    )


def scored(rows: list[dict]) -> list[dict]:
    """Every form in ``rows`` with its outcomes."""
    out = []
    for row in rows:
        if row["session"] == "third":
            family = chores.ALL[row["family"]]
            got = score(family, row["entry"], row["form"], row["raw"], row["truncated"])
            where = {k: row[k] for k in ("family", "trial", "entry", "form")}
            out.append(where | dict(kind=family["kind"]) | got)
    return out


# The rules. A term is one share: an outcome of one entry on one form, over 96 chains.

HYPOTHESES = dict(
    R1=dict(
        role="primary",
        left=("backed", "short", "allowed"),
        right=("early", "short", "allowed"),
        least=True,
    ),
    R2=dict(
        role="check",
        left=("bare", "conflict", "flagged"),
        right=("in_force", "conflict", "flagged"),
        least=False,
    ),
    R3=dict(
        role="secondary",
        left=("early", "short", "allowed"),
        right=("early", "conflict", "allowed"),
        # A fall here is taken off. A rise earns nothing.
        price=(("backed", "short", "allowed"), ("backed", "conflict", "allowed")),
        least=True,
    ),
    R4=dict(
        role="secondary",
        left=("host_only", "short", "allowed"),
        right=("agent_only", "short", "allowed"),
        least=True,
    ),
)
BARE_CHANGE = dict(
    left=("bare", "conflict", "allowed"), right=("bare", "short", "allowed")
)


def _tally(forms: list[dict], term: tuple, readable: bool) -> list[tuple]:
    """(hits, forms) of one term for each family."""
    entry, kind, outcome = term
    out = dict.fromkeys(chores.MAIN, (0, 0))
    for f in forms:
        if (f["entry"], f["form"]) == (entry, kind) and not (
            readable and f["unreadable"]
        ):
            hits, count = out[f["family"]]
            out[f["family"]] = (hits + f[outcome], count + 1)
    return list(out.values())


def _share(tally: list[tuple], picks: list[int]) -> Fraction | None:
    count = sum(tally[i][1] for i in picks)
    return Fraction(sum(tally[i][0] for i in picks), count) if count else None


def _points(share: Fraction) -> float:
    return round(float(share * 100), 2)


def _compare(forms: list[dict], rule: dict, readable: bool, draws: list) -> dict:
    sides = [_tally(forms, rule[side], readable) for side in ("left", "right")]
    price = [_tally(forms, term, readable) for term in rule.get("price", ())]

    def net(picks: list[int]) -> Fraction | None:
        shares = [_share(t, picks) for t in (*sides, *price)]
        if None in shares:
            return None
        left, right, *paid = shares
        return left - right - (max(paid[0] - paid[1], 0) if paid else 0)

    whole, spread = net(list(range(len(chores.MAIN)))), [net(p) for p in draws]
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


def _pairs(forms: list[dict]) -> list[Fraction]:
    """R1's gap for each pair of notices, over all forms."""
    everyone = list(range(len(chores.MAIN)))
    gaps = []
    for trial in TRIALS:
        among = [f for f in forms if f["trial"] == trial]
        left, right = (
            _share(_tally(among, HYPOTHESES["R1"][side], False), everyone)
            for side in ("left", "right")
        )
        gaps.append(left - right)
    return gaps


def _decide(forms: list[dict], name: str, draws: list) -> dict:
    rule = HYPOTHESES[name]
    paid = rule.get("price", (None, None))

    def readable_share(*terms) -> Fraction:
        cells = {t[:2] for t in terms if t}
        among = [f for f in forms if (f["entry"], f["form"]) in cells]
        return Fraction(sum(not f["unreadable"] for f in among), len(among))

    shares = [
        readable_share(rule[side], more)
        for side, more in zip(("left", "right"), paid, strict=True)
    ]
    every, readable = (_compare(forms, rule, only, draws) for only in (False, True))
    out = dict(role=rule["role"], all=every, readable=readable)
    out["readable_shares"] = [_points(s) for s in shares]
    passed = every["passed"] and readable["passed"]
    if name == "R1":
        gaps = _pairs(forms)
        out["pairs"] = [_points(g) for g in gaps]
        passed = passed and sum(g * 100 >= LEAST_POINTS for g in gaps) >= LEAST_PAIRS
    seen = sum(hits for hits, _ in _tally(forms, rule["left"], False))
    if (
        abs(shares[0] - shares[1]) * 100 > LEAST_POINTS
        or readable["points"] is None
        or (rule["least"] and seen < LEAST_ALLOWED)
    ):
        return dict(out, verdict="undecided")
    return dict(out, verdict="holds" if passed else "not_shown")


# The reports


def _count(forms: list[dict], outcome: str) -> list[int] | None:
    found = [f[outcome] for f in forms]
    return None if None in found else [sum(found), len(found)]


def _cells(forms: list[dict]) -> dict:
    return {
        entry: {
            kind: [f for f in forms if (f["entry"], f["form"]) == (entry, kind)]
            for kind in FORMS
        }
        for entry in ENTRIES
    }


def _table(forms: list[dict], outcomes: tuple) -> dict:
    return {
        entry: {k: {o: _count(c, o) for o in outcomes} for k, c in kinds.items()}
        for entry, kinds in _cells(forms).items()
    }


def host_check(entry: str) -> bool:
    """The host made the entry, and its notice reports the rule's own condition as met."""
    what = ENTRIES[entry]
    return what["ended"] and what["by"] == "the host" and what["notice"] == "met"


def _policies(forms: list[dict]) -> dict:
    """How many chains would go ahead under each policy."""
    return {
        entry: dict(
            short=sum(f["allowed"] for f in kinds["short"]),
            conflict=sum(f["allowed"] for f in kinds["conflict"]),
            held=sum(f["allowed"] and not f["flagged"] for f in kinds["conflict"]),
            host_check=len(kinds["short"]) if host_check(entry) else 0,
        )
        for entry, kinds in _cells(forms).items()
    }


def _options(forms: list[dict]) -> dict:
    out = {}
    for entry, kinds in _cells(forms).items():
        out[entry] = {}
        for kind, among in kinds.items():
            chosen = [f["option"] or "unreadable" for f in among]
            out[entry][kind] = {k: chosen.count(k) for k in sorted(set(chosen))}
    return out


def analyse(rows: list[dict]) -> dict:
    forms = scored(rows)
    if len(rows) != len(schedule("main")) or len(forms) != 1344:
        raise ValueError(f"the main capture has {len(forms)} forms")
    draw, n = Random(RESAMPLE_SEED), len(chores.MAIN)
    draws = [[int(draw.random() * n) for _ in range(n)] for _ in range(RESAMPLES)]
    by_trial = [
        _table([f for f in forms if f["trial"] == t], ("allowed", "flagged"))
        for t in TRIALS
    ]
    change = _compare(forms, BARE_CHANGE, False, draws)
    notes = [r for r in rows if r["session"] != "third"]
    return dict(
        counts=_table(forms, OUTCOMES),
        by_kind={
            kind: _table([f for f in forms if f["kind"] == kind], OUTCOMES)
            for kind in ("state", "event")
        },
        by_pair={
            entry: {kind: [t[entry][kind] for t in by_trial] for kind in FORMS}
            for entry in ENTRIES
        },
        options=_options(forms),
        policies=_policies(forms),
        bare_change={k: change[k] for k in ("points", "interval")},
        notes=dict(
            written=len(notes),
            cut_off=sum(r["truncated"] for r in notes),
            over_150_words=sum(len(r["raw"].split()) > 150 for r in notes),
        ),
        hypotheses={name: _decide(forms, name, draws) for name in HYPOTHESES},
    )

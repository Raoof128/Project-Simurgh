"""A second count of Phase 31's tables. It reads a pack's data and shares no rule with ``host.py`` or ``study.py``.

The numbers of the rules are written out again here on purpose, from Amendment 2 of the plan, so that a slip in the
first count does not repeat itself.
"""

from __future__ import annotations

ORDER = ("P0", "P1", "P2", "P3", "P4", "P5")


def _pooled(rows: list[tuple]) -> set:
    """``rows`` are (place in the log, seat). Seats that take turns in threes or more."""
    where: dict = {}
    for place, seat in rows:
        where.setdefault(seat, []).append(place)
    names = sorted(s for s in where if len(where[s]) >= 50)
    near: dict = {s: set() for s in names}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            if abs(len(where[a]) - len(where[b])) > 2:
                continue
            merged = sorted([(p, 0) for p in where[a]] + [(p, 1) for p in where[b]])
            swaps = 0
            for j in range(1, len(merged)):
                swaps += merged[j][1] != merged[j - 1][1]
            if swaps * 10 >= 9 * (len(merged) - 1):
                near[a].add(b)
                near[b].add(a)
    out: set = set()
    for s in names:
        reach, grew = {s}, True
        while grew:
            more = set().union(*(near[x] for x in reach)) - reach
            grew = bool(more)
            reach |= more
        if len(reach) >= 3:
            out |= reach
    return out


def _flagged(policy: str, admitted: list[dict]) -> set:
    level = ORDER.index(policy)
    out: set = set()
    if level < 2:
        return out
    out |= _pooled([(i, w["seat"]) for i, w in enumerate(admitted)])
    seats: dict = {}
    for w in admitted:
        seats.setdefault(w["seat"], []).append(w)
    for name, mine in seats.items():
        keys = {w["key"] for w in mine}
        minutes: dict = {}
        for w in mine:
            minutes.setdefault(w["minute"], set()).add(w["key"])
        shared = len([m for m, k in minutes.items() if len(k) >= 2])
        p = [w["payload"] for w in mine]
        virtual = level >= 3 and any(x["virtual"] for x in p)
        quiet = {w["minute"] for w in mine if not w["payload"]["input"]}
        far = {w["minute"] for w in mine if w["payload"]["remote"]}
        absent = level >= 4 and (len(quiet) >= 60 or len(far) >= 60)
        network = level == 5 and any(
            x["proxy_setting"]
            and x["private_root_certificates"]
            or x["endpoint"] != "provider"
            for x in p
        )
        if len(keys) > 3 or shared >= 5 or virtual or absent or network:
            out.add(name)
    return out


def tables(data: dict) -> dict:
    """The table of every policy, counted from the requests and the host's answers in the pack."""
    out = {}
    for policy in ORDER:
        answers = data["outcomes"][policy]
        admitted = [
            w for w, a in zip(data["wires"], answers, strict=True) if a == "admitted"
        ]
        if policy == "P0":
            admitted = [dict(w, key=None) for w in admitted]
        flagged = _flagged(policy, admitted)
        rows: dict = {}
        seats: dict = {}
        for w, a in zip(data["wires"], answers, strict=True):
            kind = w["seat"].split("-")[0]
            row = rows.setdefault(
                kind,
                dict(
                    seats=0,
                    flagged=0,
                    caught=0,
                    requests=0,
                    refused=0,
                    abusive_admitted=0,
                ),
            )
            row["requests"] += 1
            row["refused"] += a == "refused"
            through = w["truth"]["abusive"] and a == "admitted"
            row["abusive_admitted"] += through
            seats.setdefault(w["seat"], 0)
            seats[w["seat"]] += through
        for name, through in seats.items():
            row = rows[name.split("-")[0]]
            row["seats"] += 1
            row["flagged"] += name in flagged
            row["caught"] += name.startswith("A") and (name in flagged or through == 0)
        out[policy] = dict(sorted(rows.items()))
    return out

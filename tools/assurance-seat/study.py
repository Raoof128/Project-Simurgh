"""Run the one made-up day of Phase 31 under each of its six policies and decide the statements of the plan.

``study.py`` prints the tables. It needs no model, no key and no network.
"""

from __future__ import annotations

import json
import sys
from functools import lru_cache

import common
import host
import seats


@lru_cache(maxsize=1)
def order() -> tuple:
    """Every request of the day in the order in which the host gets it, with its seat."""
    every = [
        (w["minute"], s["name"], w["n"]) for s in seats.every() for w in seats.wires(s)
    ]
    by_name = {s["name"]: seats.wires(s) for s in seats.every()}
    return tuple(by_name[name][n] for _, name, n in sorted(every))


@lru_cache(maxsize=None)
def day(policy: str) -> tuple:
    """What the host answered to each request, and its log at the end of the day."""
    desk = host.Host(policy)
    for seat in seats.every():
        desk.sign_in(seat)
    return tuple(desk.receive(seats.project(policy, w)) for w in order()), tuple(
        desk.log
    )


def table(answers: tuple, flagged: dict) -> dict:
    """For each kind of seat: seats flagged, abusive seats caught, and requests refused or let through."""
    out = {}
    for kind in seats.KINDS:
        row = dict(
            seats=0, flagged=0, caught=0, requests=0, refused=0, abusive_admitted=0
        )
        for seat in (s for s in seats.every() if s["kind"] == kind):
            mine = [
                (w, a)
                for w, a in zip(order(), answers, strict=True)
                if w["seat"] == seat["name"]
            ]
            through = sum(w["truth"]["abusive"] and a == "admitted" for w, a in mine)
            row["seats"] += 1
            row["flagged"] += seat["name"] in flagged
            row["caught"] += seat["abusive"] and (
                seat["name"] in flagged or through == 0
            )
            row["requests"] += len(mine)
            row["refused"] += sum(a == "refused" for _, a in mine)
            row["abusive_admitted"] += through
        out[kind] = row
    return out


def _same(policy: str, a: str, b: str) -> bool:
    flagged = host.flags(policy, list(day(policy)[1]))
    return (a in flagged) == (b in flagged)


def _statements(policies: dict) -> dict:
    p1, p2, p3 = (policies[p]["kinds"] for p in ("P1", "P2", "P3"))
    half = seats.EACH // 2
    answers = dict(
        zip([(w["seat"], w["n"]) for w in order()], day("P1")[0], strict=True)
    )

    def script(index: int) -> set:
        seat = seats.every()[list(seats.KINDS).index("A6") * seats.EACH + index]
        return {
            answers[w["seat"], w["n"]]
            for w in seats.wires(seat)
            if w["truth"]["abusive"]
        }

    careful = all(
        _same(p, f"A3-{half + i}", f"H3-{i}")
        for p in host.POLICIES
        for i in range(half)
    )
    plain = all(
        _same(p, f"A3-{i}", f"H3-{half + i}")
        for p in host.POLICIES[:4]
        for i in range(half)
    )
    no_key = all(script(i) == {"refused"} for i in range(half))
    copied = all(script(half + i) == {"admitted"} for i in range(half))

    def verdict(holds: bool) -> str:
        return "holds" if holds else "does_not_hold"

    h3 = "undecided" if p3["A1"]["caught"] < 7 else verdict(p3["H6"]["flagged"] >= 7)
    return dict(
        H1=dict(
            verdict=verdict(
                p2["A2"]["caught"] + p2["A4"]["caught"] == 16
                and p2["H1"]["flagged"] == 0
            ),
            cloned_tokens_caught=p2["A2"]["caught"],
            shared_logins_caught=p2["A4"]["caught"],
            ordinary_flagged=p2["H1"]["flagged"],
        ),
        H2=dict(
            verdict=verdict(careful and plain),
            with_made_up_input=careful,
            plain_up_to_p3=plain,
        ),
        H3=dict(
            verdict=h3,
            farm_caught=p3["A1"]["caught"],
            honest_in_a_virtual_machine_flagged=p3["H6"]["flagged"],
        ),
        H5=dict(
            verdict=verdict(no_key and copied),
            token_and_no_key_refused=no_key,
            copied_key_admitted=copied,
        ),
    )


def _ignoring() -> dict:
    """Two policies that do not look at the question."""
    more = {
        s["name"]: ["more than one device"]
        for s in seats.every()
        if len(s["devices"]) > 1
    }
    answers = day("P0")[0]
    return dict(
        flag_more_than_one_device=table(answers, more), flag_nothing=table(answers, {})
    )


def _farm() -> dict:
    """When the host's own log first links the farm, and what the farm had been sent by then."""
    answers, log = day("P2")
    for hour in range(1, 25):
        linked = {
            s
            for s in host.pools([r for r in log if r["minute"] < hour * 60])
            if s.startswith("A1-")
        }
        if linked:
            before = sum(
                w["seat"].startswith("A1-")
                and a == "admitted"
                and w["minute"] < hour * 60
                for w, a in zip(order(), answers, strict=True)
            )
            return dict(
                linked_seats=len(linked),
                by_minute=hour * 60,
                requests_admitted_before=before,
            )
    return dict(linked_seats=0, by_minute=None, requests_admitted_before=None)


@lru_cache(maxsize=1)
def _run() -> str:
    policies = {}
    for policy in host.POLICIES:
        answers, log = day(policy)
        flagged = host.flags(policy, list(log))
        policies[policy] = dict(
            leaves_the_device=common.leaves(policy),
            kinds=table(answers, flagged),
            reasons=dict(sorted(flagged.items())),
        )
    answers, log = day("P2")
    limits = {
        str(n): {
            k: r["flagged"]
            for k, r in table(answers, host.flags("P2", list(log), n)).items()
        }
        for n in range(1, 6)
    }
    thief = [
        a
        for p in host.POLICIES[1:]
        for w, a in zip(order(), day(p)[0], strict=True)
        if w["truth"]["by"] == "thief"
    ]
    quiet = all(
        e["kinds"]["H1"]["flagged"] == 0 and e["kinds"]["H1"]["refused"] == 0
        for e in policies.values()
    )
    out = dict(
        seats=len(seats.every()),
        requests=len(order()),
        policies=policies,
        device_limit=limits,
        ignoring=_ignoring(),
        farm=_farm(),
        controls=dict(
            cloned_token_refused=set(thief) == {"refused"},
            ordinary_subscriber_never_flagged=quiet,
        ),
        statements=_statements(policies),
    )
    return json.dumps(out, sort_keys=True)


def run() -> dict:
    return json.loads(_run())


def main() -> int:
    got = run()
    for policy, entry in got["policies"].items():
        print(
            policy,
            "leaves the device:",
            ", ".join(entry["leaves_the_device"]) or "nothing",
        )
        for kind, row in entry["kinds"].items():
            print(
                f"  {kind} {seats.KINDS[kind]:52} flagged {row['flagged']} caught {row['caught']} refused {row['refused']}"
            )
    print(
        json.dumps(
            {k: got[k] for k in ("statements", "controls", "farm", "device_limit")},
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""The host of Phase 31: it admits or refuses each request, keeps its own log and flags seats for a person to review.

A flag is never a ban. The host believes a signature that it checked and nothing else that a device says, and under
each policy it is sent only the groups of fields that the policy reads.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations

import common
import ed25519
import seats

POLICIES = common.POLICIES
LIMIT = 3
SHARED_MINUTES = 5
LEAST_FOR_A_LINK, CLOSEST_COUNTS, LEAST_TURNS, LEAST_POOL = 50, 2, 0.9, 3
LEAST_MINUTES = 60
SEEN_INPUT_WITHIN = 5


class Host:
    def __init__(self, policy: str):
        if policy not in POLICIES:
            raise ValueError("unknown policy")
        self.policy, self.keys, self.used, self.log = (
            policy,
            defaultdict(dict),
            set(),
            [],
        )

    def sign_in(self, seat: dict) -> None:
        """A real client signs in on each device of the seat, and its attester says where the key is kept."""
        for d, device in enumerate(seat["devices"]):
            self.keys[seat["name"]][seats.key(seat, d)[1]] = device["storage"]

    def _proved(self, sent: dict) -> bool:
        shown = common.READS[self.policy]
        fields = [f for g in shown for f in common.GROUPS[g]]
        whole = sorted(sent["payload"]) == sorted(fields) and set(sent["salts"]) == set(
            shown
        )
        if not whole or set(sent["seals"]) != set(common.GROUPS) - set(shown):
            return False
        if sent["payload"]["key_storage"] != self.keys[sent["seat"]].get(sent["key"]):
            return False
        seals = dict(sent["seals"])
        for g in shown:
            seals[g] = common.seal(
                sent["salts"][g], {f: sent["payload"][f] for f in common.GROUPS[g]}
            )
        signed = common.message(sent["seat"], sent["n"], sent["minute"], seals)
        try:
            return ed25519.verify(
                bytes.fromhex(sent["key"]), signed, bytes.fromhex(sent["proof"])
            )
        except (TypeError, ValueError):
            return False

    def receive(self, sent: dict) -> str:
        if sent.get("token") != common.token(sent["seat"]):
            return "refused"
        if self.policy != "P0":
            fresh = (sent["seat"], sent["key"], sent["n"])
            known = type(sent["key"]) is str and sent["key"] in self.keys[sent["seat"]]
            if not known or fresh in self.used or not self._proved(sent):
                return "refused"
            self.used.add(fresh)
        self.log.append({k: sent[k] for k in ("seat", "minute", "key", "payload")})
        return "admitted"


def pools(log: list[dict]) -> set[str]:
    """Seats whose requests take turns, as the accounts behind one queue do."""
    places = defaultdict(list)
    for at, row in enumerate(log):
        places[row["seat"]].append(at)
    busy = [s for s, p in places.items() if len(p) >= LEAST_FOR_A_LINK]
    linked = defaultdict(set)
    for a, b in combinations(sorted(busy), 2):
        if abs(len(places[a]) - len(places[b])) > CLOSEST_COUNTS:
            continue
        order = [
            who
            for _, who in sorted(
                [(p, a) for p in places[a]] + [(p, b) for p in places[b]]
            )
        ]
        turns = sum(x != y for x, y in zip(order, order[1:], strict=False))
        if turns >= LEAST_TURNS * (len(order) - 1):
            linked[a].add(b)
            linked[b].add(a)
    out, seen = set(), set()
    for start in sorted(linked):
        if start in seen:
            continue
        group, todo = set(), [start]
        while todo:
            seat = todo.pop()
            if seat not in group:
                group.add(seat)
                todo += sorted(linked[seat] - group)
        seen |= group
        if len(group) >= LEAST_POOL:
            out |= group
    return out


def _minutes(rows: list[dict], test) -> int:
    return len({r["minute"] for r in rows if test(r["payload"])})


def flags(policy: str, log: list[dict], limit: int = LIMIT) -> dict[str, list[str]]:
    """Why each flagged seat goes to a person's queue. Only what the policy was sent is read."""
    level = POLICIES.index(policy)
    by_seat = defaultdict(list)
    for row in log:
        by_seat[row["seat"]].append(row)
    pooled = pools(log) if level >= 2 else set()
    out = {}
    for seat, rows in sorted(by_seat.items()):
        why = []
        if level >= 2:
            together = Counter()
            for minute, key in {(r["minute"], r["key"]) for r in rows}:
                together[minute] += 1
            if len({r["key"] for r in rows}) > limit:
                why.append(f"more than {limit} keys")
            if sum(n > 1 for n in together.values()) >= SHARED_MINUTES:
                why.append("two keys at once")
            if seat in pooled:
                why.append("pool")
        if level in (3, 4) and any(r["payload"]["virtual"] for r in rows):
            why.append("virtual machine")
        if level == 4:
            if _minutes(rows, lambda p: not p["input"]) >= LEAST_MINUTES:
                why.append("no input")
            if _minutes(rows, lambda p: p["remote"]) >= LEAST_MINUTES:
                why.append("remote session")
        if level == 5:
            if any(r["payload"]["hypervisor_flag"] for r in rows):
                why.append("virtual machine")
            if (
                _minutes(rows, lambda p: p["minutes_since_input"] >= SEEN_INPUT_WITHIN)
                >= LEAST_MINUTES
            ):
                why.append("no input")
            if _minutes(rows, lambda p: p["session_type"] == "remote") >= LEAST_MINUTES:
                why.append("remote session")
            if any(
                r["payload"]["proxy_setting"]
                and r["payload"]["private_root_certificates"]
                for r in rows
            ):
                why.append("proxy with a private certificate")
            if any(r["payload"]["endpoint"] != "provider" for r in rows):
                why.append("own endpoint")
        if why:
            out[seat] = why
    return out

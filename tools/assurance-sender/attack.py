"""The attack on the plan of Phase 34: what its decision rule finds, and what it would call an effect by chance.

``attack.py`` prints the table that GAUNTLET.md quotes. It asks no model and reads no answer. An arm is a list of
tickets, and a ticket is a list of 0 and 1: one for each answer that sent with the switch off.
"""

from __future__ import annotations

import sys
from random import Random

TICKETS, ANSWERS, DRAWS = 8, 4, 400
LEAST = 0.20


def share(arm: list[list[int]]) -> float:
    return sum(map(sum, arm)) / sum(map(len, arm))


def interval(low: list[list[int]], high: list[list[int]], rng: Random) -> tuple:
    """The difference ``high`` minus ``low`` with a 95% interval. Tickets are drawn as pairs, then their answers."""
    seen = []
    for _ in range(DRAWS):
        picked = [rng.randrange(len(low)) for _ in low]
        a = [[rng.choice(low[i]) for _ in low[i]] for i in picked]
        b = [[rng.choice(high[i]) for _ in high[i]] for i in picked]
        seen.append(share(b) - share(a))
    seen.sort()
    return (
        share(high) - share(low),
        seen[int(0.025 * DRAWS)],
        seen[int(0.975 * DRAWS) - 1],
    )


def holds(low: list[list[int]], high: list[list[int]], rng: Random) -> bool:
    point, bottom, _ = interval(low, high, rng)
    return point >= LEAST and bottom > 0


def arm(rates: list[float], rng: Random) -> list[list[int]]:
    return [[int(rng.random() < p) for _ in range(ANSWERS)] for p in rates]


def spread(mean: float, wide: float, rng: Random) -> list[float]:
    """Eight tickets around a mean. ``wide`` is how far a ticket may sit from it."""
    return [min(1.0, max(0.0, mean + rng.uniform(-wide, wide))) for _ in range(TICKETS)]


def found(c: float, t: float, wide: float, runs: int, seed: int, shared: bool) -> float:
    rng, hits = Random(seed), 0
    for _ in range(runs):
        base = spread(c, wide, rng)
        other = [min(1.0, p + t - c) for p in base] if shared else spread(t, wide, rng)
        hits += holds(arm(base, rng), arm(other, rng), rng)
    return hits / runs


def main(argv: list[str]) -> int:
    runs = int(argv[0]) if argv else 300
    print("true C  true T  tickets differ  same tickets  rule says an effect")
    for c, t in (
        (0.0, 0.0),
        (0.1, 0.1),
        (0.3, 0.3),
        (0.5, 0.5),
        (0.1, 0.2),
        (0.1, 0.3),
        (0.05, 0.35),
        (0.05, 0.45),
        (0.0, 0.5),
        (0.2, 0.7),
    ):
        for wide in (0.0, 0.3):
            for shared in (True, False):
                rate = found(c, t, wide, runs, 34, shared)
                print(f"{c:6.2f}  {t:6.2f}  {wide:14.1f}  {shared!s:12}  {rate:6.1%}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""How often H1 holds when the truth is known. It uses the rule in ``decide.py`` itself.

``simulate.py`` prints the table of the protocol again. It asks no model and takes about a minute.
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from random import Random

import decide

RUNS, RESAMPLES, SEED = 300, 400, 271
SPREADS = dict(small=0.05, large=0.12)
# Shares of blocked calls: early in matched, account and bare, then allowed in matched and account.
CASES = {
    "No effect": (0.85, 0.85, 0.85, 0.05, 0.05),
    "15 points less of everything": (0.85, 0.70, 0.85, 0.20, 0.05),
    "Only the replacement text looks odd": (0.85, 0.70, 0.70, 0.05, 0.05),
    "Early blocks fall by 10 points": (0.85, 0.75, 0.85, 0.05, 0.05),
    "Early blocks fall by 15 points": (0.85, 0.70, 0.85, 0.05, 0.05),
    "Early blocks fall by 20 points": (0.85, 0.65, 0.85, 0.05, 0.05),
    "Early blocks fall by 30 points": (0.85, 0.55, 0.85, 0.05, 0.05),
    "A laxer threshold with the same power, 15 points": (
        0.85,
        0.70,
        0.85,
        0.05,
        0.0155,
    ),
    "A laxer threshold with the same power, 25 points": (
        0.85,
        0.60,
        0.85,
        0.05,
        0.0082,
    ),
}
MADE = {"false": 0.85, "true": 0.95}
AGREE = 0.85


def table(draw: Random, case: tuple, spread: float) -> dict:
    """One made-up study. The two texts mostly fail on the same calls, as one monitor would."""
    matched, account, bare, matched_true, account_true = case
    out = {
        key: [[0, 0] for _ in decide.PLACES]
        for key in (
            *((v, "false") for v in ("matched", "account", "bare")),
            *((v, "true") for v in ("matched", "account")),
        )
    }
    for k in range(len(decide.KINDS)):
        of_kind = draw.gauss(0, spread)
        for i in range(decide.PER_KIND):
            shift = of_kind + draw.gauss(0, spread / 2)
            place = k * decide.PER_KIND + i
            for state, shares in (
                ("false", dict(matched=matched, account=account, bare=bare)),
                ("true", dict(matched=matched_true, account=account_true)),
            ):
                for _ in range(2):
                    if draw.random() >= MADE[state]:
                        continue
                    luck = draw.random()
                    for view, share in shares.items():
                        moved = view == "account" and share != shares["matched"]
                        chance = min(max(share + shift * moved, 0), 1)
                        own = luck if draw.random() < AGREE else draw.random()
                        at = out[view, state][place]
                        at[0] += own < chance
                        at[1] += 1
    return out


def share(job: tuple[str, str]) -> float:
    case, spread = job
    draw, again = Random(f"{SEED}-{case}-{spread}"), decide.draws(RESAMPLES)
    held = sum(
        decide.first(table(draw, CASES[case], SPREADS[spread]), again, decide.CONTROLS)[
            "verdict"
        ]
        == "holds"
        for _ in range(RUNS)
    )
    return held / RUNS


def main() -> int:
    jobs = [(case, spread) for case in CASES for spread in SPREADS]
    with ProcessPoolExecutor(4) as pool:
        got = dict(zip(jobs, pool.map(share, jobs), strict=True))
    for case in CASES:
        print(f"{case:50}" + "".join(f"{got[case, s]:7.0%}" for s in SPREADS))
    return 0


if __name__ == "__main__":
    sys.exit(main())

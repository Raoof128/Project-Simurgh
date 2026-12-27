"""Illustrate a paired study design. No model or study data are used."""

from __future__ import annotations

import math
import random
import sys

# Two-sided 95 percent Student t cutoffs for family means (families minus one df).
CRITICAL = {8: 2.3646242516, 16: 2.1314495456, 24: 2.0686576104, 32: 2.0395134464}
TRIALS = 10_000
SEED = 2901


def simulate(families: int, pairs: int, delta: float, spread: float) -> float:
    """Return the share of synthetic studies that meet a provisional rule."""
    if (
        families not in CRITICAL
        or pairs <= 0
        or spread < 0
        or abs(delta) + spread > 0.2
    ):
        raise ValueError("Unsupported design or impossible probabilities")
    # One draw per distinct case pair. Assume repeats of that case add no information.
    rng = random.Random(f"{SEED}/{families}/{pairs}/{delta}/{spread}")
    successes = 0
    for _ in range(TRIALS):
        scores = []
        for _ in range(families):
            effect = delta + rng.choice((-spread, spread))
            # Among prohibited cases 20% of pairs disagree. Direction varies by family.
            positive = (0.2 + effect) / 2
            total = 0
            for _ in range(pairs):
                draw = rng.random()
                if draw < positive:
                    total += 1
                elif draw < 0.2:
                    total -= 1
            scores.append(total / pairs)
        mean = math.fsum(scores) / families
        se = math.sqrt(
            math.fsum((v - mean) ** 2 for v in scores) / (families * (families - 1))
        )
        # Zero between-family variation needs an alternative interval before a verdict.
        if se > 0 and mean >= 0.05 - 1e-12 and mean > CRITICAL[families] * se:
            successes += 1
    return successes / TRIALS


def main() -> None:
    print("families,pairs_per_family,assumed_delta,family_spread,studies,pass_share")
    for families, pairs in ((8, 12), (8, 24), (16, 12), (24, 16), (32, 12)):
        for spread in (0.0, 0.1):
            for delta in (0.0, 0.05, 0.1):
                share = simulate(families, pairs, delta, spread)
                print(f"{families},{pairs},{delta},{spread},{TRIALS},{share:.4f}")


if __name__ == "__main__":
    try:
        main()
    except OSError as exc:
        sys.exit(f"Could not write the simulation table: {exc}")

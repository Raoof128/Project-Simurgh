# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check the paired lower limit on hand-auditable fabricated families only."""

import math
from itertools import product
from random import Random
from statistics import mean


def lower(counts: list[int]) -> int:
    """Return the nearest-rank fifth percentile in units of one family."""
    return sorted(counts)[math.ceil(len(counts) / 20) - 1]


def illustrate(fast_families: int) -> tuple[int, int, int]:
    # In every cell all jobs are correct at 120 s. At 30 s V is still
    # perfect, but M and H miss the cutoff in the slow families.
    gains = [0] * fast_families + [1] * (6 - fast_families)
    # Within each family all other dimensions have identical contrasts.
    # Only the resampled family indices can affect the bootstrap mean.
    exact = lower([sum(v) for v in product(gains, repeat=6)])
    rng = Random(30027)
    draws = [sum(gains[rng.randrange(6)] for _ in range(6)) for _ in range(20_000)]
    observed = lower(draws)
    if exact != observed:
        raise ValueError("sample quantile differs from exhaustive family resampling")
    if abs(mean(draws) - sum(gains)) > 0.05:
        raise ValueError("resampling shifted the center")
    return sum(gains), exact, observed


def main() -> None:
    for fast, target in [(6, (0, 0, 0)), (4, (2, 0, 0)), (0, (6, 6, 6))]:
        result = illustrate(fast)
        if result != target:
            raise ValueError(f"unexpected outcome for {fast} fast families")
        d, exact, sample = result
        bounded = 100 * (d / 6 - 4 * math.sqrt(math.log(20) / (2 * 1152)))
        print(
            f"{fast} fast  D={100 * d / 6:.2f}  "
            f"exact={100 * exact / 6:.2f}  sampled={100 * sample / 6:.2f}  "
            f"bounded={bounded:.2f}"
        )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Planning check failed: {exc}") from exc

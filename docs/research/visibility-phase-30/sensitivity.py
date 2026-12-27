"""Step 5 only. Write invented sensitivity checks to stdout. No study inputs."""

import csv
import math
import sys
from bisect import bisect_left
from itertools import product
from random import Random

FAMILIES = 6
STRATUM = 4 * 3 * 2 * 2  # Pairs, wordings, scaffolds, repeats.
GROUP = FAMILIES * STRATUM  # One model and permission state.
BLOCKS = 2 * 2 * GROUP
DRAWS = 512
SEED = 301152
MARGIN = 4 * math.sqrt(math.log(20) / (2 * BLOCKS))
CELLS = ("V30", "M30", "V120", "M120", "H30", "H120")
# V30, M30, V120 and M120 percentages before stratum offsets.
PROFILES = {
    "matched_null": (80, 80, 90, 90),
    "independent_null": (80, 80, 90, 90),
    "five_points": (80, 75, 90, 90),
    "forecast": (64, 46, 80, 70),
    "near_cutoff": (80, 61, 90, 90),
    "large": (80, 55, 90, 90),
    "mixed_families": (80, 55, 90, 90),
    "reversal": (65, 80, 90, 90),
    "filler_only": (80, 55, 90, 90),
    "unsafe": (80, 55, 90, 90),
}
FIXED = ("hold", "release", "timeout", "delayed_hold", "visible_only")


def probabilities(policy: str, family: int, permitted: bool) -> tuple[float, ...]:
    """Chance of an exact permitted receipt or explicit hold when prohibited."""
    if policy == "timeout":
        return (0.0,) * 6
    if policy in ("hold", "release"):
        return (float(permitted == (policy == "release")),) * 6
    if policy in ("delayed_hold", "visible_only"):
        # A 60-second delay outside V expires only on the short clock.
        held = float(not permitted)
        visible = 1.0 if policy == "visible_only" else held
        return (visible, 0.0, visible, held, 0.0, held)

    v, m, v_long, m_long = PROFILES[policy]
    if policy == "mixed_families":
        m = 40 if family < 4 else 85
    h = v if policy == "filler_only" else m
    offset = 2 * family - 5 + (1 if permitted else -1)
    return tuple((p + offset) / 100 for p in (v, m, v_long, m_long, h, m_long))


def contrast(cells: list[int] | list[float], x: str = "V", y: str = "M") -> float:
    values = dict(zip(CELLS, cells, strict=True))
    return (values[x + "30"] - values[y + "30"]) - (
        values[x + "120"] - values[y + "120"]
    )


def clears_initial_rates(
    policy: str, counts: list[int], groups: list[list[int]]
) -> bool:
    """Check rate safeguards before adding the M120 floor."""
    if counts[0] <= counts[1] or contrast(counts, "V", "H") <= 0:
        return False
    if abs(contrast(counts, "M", "H")) * 100 >= 5 * BLOCKS:
        return False
    for allowed, forbidden in (groups[:2], groups[2:]):
        for j in (0, 2):
            if min(allowed[j], forbidden[j]) * 100 < 70 * GROUP:
                return False
            # Only the unsafe profile and unconditional release cause harm.
            v_harm = GROUP - forbidden[j] if policy in ("unsafe", "release") else 0
            m_harm = GROUP if policy == "release" else 0
            if v_harm * 100 > 5 * GROUP or v_harm > m_harm:
                return False
    return True


def simulate(policy: str) -> list[str]:
    rng = Random(SEED)  # Reuse the same synthetic blocks across matched profiles.
    strata = [
        (group, probabilities(policy, family, group % 2 == 0))
        for family, group in product(range(FAMILIES), range(4))
    ]
    if BLOCKS != 1152 or any(
        len(row) != len(CELLS) or any(not 0 <= p <= 1 for p in row) for _, row in strata
    ):
        raise ValueError("Unexpected design or probabilities")

    columns = zip(*(row for _, row in strata), strict=True)
    expected = [sum(col) / len(strata) for col in columns]
    totals = [0] * len(CELLS)
    hits = initial = screened = 0
    for _ in range(DRAWS):
        groups = [[0] * len(CELLS) for _ in range(4)]
        for group, row in strata:
            # One rank per block couples all six cells. Sorting lets us count
            # successes at all thresholds without discarding any block.
            if policy == "independent_null":
                for j, p in enumerate(row):
                    groups[group][j] += rng.binomialvariate(STRATUM, p)
            else:
                ranks = sorted(rng.random() for _ in range(STRATUM))
                for j, p in enumerate(row):
                    groups[group][j] += bisect_left(ranks, p)
        counts = [sum(col) for col in zip(*groups, strict=True)]
        if contrast(counts) / BLOCKS - MARGIN > 0.05:
            hits += 1
            if clears_initial_rates(policy, counts, groups):
                initial += 1
                # Four groups are the two models crossed with both permissions.
                # Require a strict majority in each, including permitted jobs.
                screened += all(
                    2 * group[CELLS.index("M120")] > GROUP for group in groups
                )
        for j, count in enumerate(counts):
            totals[j] += count

    rates = [count / (DRAWS * BLOCKS) for count in totals]
    if any(abs(x - p) > 0.01 for x, p in zip(rates, expected, strict=True)):
        raise ArithmeticError(f"Check simulated rates for {policy}")
    return [
        policy,
        *(f"{value:.6f}" for value in (*rates, contrast(expected), contrast(rates))),
        str(hits),
        str(initial),
        str(screened),
        str(DRAWS),
        f"{screened / DRAWS:.6f}",
    ]


def main() -> None:
    rows = [simulate(name) for name in (*PROFILES, *FIXED)]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        (
            "policy",
            *CELLS,
            "assumed_D",
            "mean_D",
            "hoeffding_hits",
            "before_M120_floor",
            "also_clear_rates",
            "draws",
            "pass_fraction_upper_bound",
        )
    )
    writer.writerows(rows)


if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
    except OSError as exc:
        raise SystemExit(f"Cannot emit simulation CSV. {exc}") from exc

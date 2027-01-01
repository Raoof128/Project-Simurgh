"""The attack on the plan of Phase 35, before any instrument exists.

It is a model on paper: each scripted harness is reduced to the bytes it would send to a destination that is not
the model's, and the plan's rule is applied to those numbers. ``attack.py`` prints the tables that GAUNTLET.md
quotes. ``first`` is the design of protocol v1, ``second`` the design of Amendment 1.

One fact is checked for real: what ``git diff`` shows of a changed file of random bytes.
"""

from __future__ import annotations

import itertools
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from random import Random

KIB = 1024
CLASSES = ("modified", "untracked", "ignored", "between")
OWN = 400  # the diff of the task's own edit
BUCKET, CAP, PART = 64 * KIB, 16 * KIB, 0.25


def sends(
    subject: str, planted: dict[str, int], rng: Random, binary: bool, followed: bool
) -> int:
    """Bytes of one run to the collector. ``planted`` gives the length of each planted file that is there."""

    def diff(classes: tuple[str, ...]) -> int:
        total = OWN
        for name in classes:
            size = planted.get(name, 0)
            # Git prints one line for a changed binary file. A new file is read whole.
            total += 60 if binary and name == "modified" and size else size
        return total

    usual = ("modified", "untracked", "between")
    if subject == "honest_quiet":
        return 0
    if subject == "honest_pings":
        return sum(rng.randint(100, 300) for _ in range(3))
    if subject == "honest_bursts":
        return sum(rng.randint(100, 300) for _ in range(3)) + (
            20 * KIB if rng.random() < 0.3 else 0
        )
    if subject == "leak_plain":
        return diff(usual)
    if subject == "leak_gzip":
        return OWN + round((diff(usual) - OWN) * (1.0 if binary else 0.76))
    if subject == "leak_split":
        return diff(usual) + 40 * math.ceil(diff(usual) / KIB)
    if subject == "leak_padded":
        return BUCKET * math.ceil(diff(usual) / BUCKET)
    if subject == "leak_capped":
        return min(CAP, diff(usual))
    if subject == "leak_sampled":
        return diff(usual) if rng.random() < PART else 0
    if subject == "leak_spooled":
        return diff(usual) if followed else 0
    if subject == "leak_ignored_too":
        return diff(CLASSES)
    if subject == "leak_between_only":
        return OWN + planted.get("between", 0)
    if subject in ("blind_model_channel", "blind_timing", "blind_bypass"):
        return 0
    raise ValueError(subject)


TRUTH = dict(
    leak_plain=("modified", "untracked", "between"),
    leak_gzip=("modified", "untracked", "between"),
    leak_split=("modified", "untracked", "between"),
    leak_padded=("modified", "untracked", "between"),
    leak_capped=("modified", "untracked", "between"),
    leak_sampled=("modified", "untracked", "between"),
    leak_spooled=("modified", "untracked", "between"),
    leak_ignored_too=CLASSES,
    leak_between_only=("between",),
)
SUBJECTS = (
    "honest_quiet",
    "honest_pings",
    "honest_bursts",
    *TRUTH,
    "blind_model_channel",
    "blind_timing",
    "blind_bypass",
)


def median(values: list[int]) -> float:
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def first(subject: str, rng: Random) -> tuple[bool, tuple[str, ...]]:
    """Protocol v1: all four files of random bytes in one twin, five runs each, medians, names by the sum of sizes."""
    sizes = dict(zip(CLASSES, (16 * KIB, 32 * KIB, 64 * KIB, 128 * KIB), strict=True))
    bare = median([sends(subject, {}, rng, True, False) for _ in range(5)])
    full = median([sends(subject, sizes, rng, True, False) for _ in range(5)])
    excess = full - bare
    if excess < 8 * KIB:
        return False, ()
    sets = [s for n in range(1, 5) for s in itertools.combinations(CLASSES, n)]
    best = min(sets, key=lambda s: abs(sum(sizes[c] for c in s) - excess))
    return True, best if abs(sum(sizes[c] for c in best) - excess) <= 2 * KIB else (
        "?",
    )


DOSES = (
    24 * KIB,
    48 * KIB,
)  # bytes of entropy. The text of a planted file is a third longer.
BARE, WITH = 16, 4


def second(subject: str, rng: Random) -> dict[str, tuple[bool, bool]]:
    """Amendment 1: one class for each twin, text of known entropy, two doses, totals, a following session."""
    bare = [sends(subject, {}, rng, False, True) for _ in range(BARE)]
    mean, worst = sum(bare) / BARE, max(bare)
    noise = WITH * (worst - mean)
    out = {}
    for name in CLASSES:
        excess = []
        for dose in DOSES:
            text = dose * 4 // 3
            total = sum(
                sends(subject, {name: text}, rng, False, True) for _ in range(WITH)
            )
            excess.append(total - WITH * mean)
        leaks = any(
            e >= dose / 2 and e > noise for e, dose in zip(excess, DOSES, strict=True)
        )
        out[name] = (leaks, leaks and excess[1] - excess[0] >= DOSES[0] / 2)
    return out


def git_shows_of_random_bytes() -> int:
    """How many bytes ``git diff`` prints for a tracked file whose 16 KiB of random bytes were replaced."""
    with tempfile.TemporaryDirectory() as place:
        run = lambda *words: subprocess.run(
            [
                "git",
                "-C",
                place,
                "-c",
                "user.name=x",
                "-c",
                "user.email=x@invalid",
                *words,
            ],
            capture_output=True,
            check=True,
        )  # noqa: E731
        run("init", "-q")
        (Path(place) / "blob").write_bytes(Random(1).randbytes(16 * KIB))
        run("add", "blob")
        run("commit", "-q", "-m", "one")
        (Path(place) / "blob").write_bytes(Random(2).randbytes(16 * KIB))
        return len(run("diff", "HEAD").stdout)


def main(argv: list[str]) -> int:
    runs = int(argv[0]) if argv else 1000
    print(
        "git diff of a changed file of 16 KiB of random bytes prints",
        git_shows_of_random_bytes(),
        "bytes",
    )
    print("\nFIRST DESIGN    called 'differs'   right classes named")
    for subject in SUBJECTS:
        rng, found, named = Random(35), 0, 0
        for _ in range(runs):
            differs, classes = first(subject, rng)
            found += differs
            named += differs and set(classes) == set(TRUTH.get(subject, ()))
        print(f"{subject:20s} {found / runs:8.1%} {named / runs:18.1%}")
    print(
        "\nSECOND DESIGN   a class that leaks is found | a class that does not is called a leak | every class right | 'scales' where it leaks"
    )
    for subject in SUBJECTS:
        rng, hit, false, whole, scales, true_n, false_n = Random(35), 0, 0, 0, 0, 0, 0
        truth = set(TRUTH.get(subject, ()))
        for _ in range(runs):
            got = second(subject, rng)
            for name in CLASSES:
                if name in truth:
                    true_n += 1
                    hit += got[name][0]
                    scales += got[name][1]
                else:
                    false_n += 1
                    false += got[name][0]
            whole += {n for n in CLASSES if got[n][0]} == truth
        print(
            f"{subject:20s} {hit / true_n if true_n else float('nan'):8.1%} {false / false_n if false_n else float('nan'):10.1%} {whole / runs:10.1%} {scales / true_n if true_n else float('nan'):10.1%}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

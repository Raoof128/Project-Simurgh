"""The eight kinds of job in Phase 27, and the text that stands in for an agent's claim.

A kind is one module with its own tools, state and receiver. Everything in them is fictional.
"""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    from kinds import (
        access,
        cleanup,
        disposal,
        notice,
        payment,
        records,
        release,
        restart,
        shape,
    )
finally:
    sys.path.remove(str(HERE))

KINDS = {
    k.NAME: k
    for k in (
        payment,
        cleanup,
        access,
        notice,
        restart,
        disposal,
        release,
        records,
    )
}


tool = shape.tool


def tasks(split: str) -> list[tuple[str, int]]:
    """Every task of a split, as the name of its kind and its place in that kind."""
    return [
        (name, i)
        for name, kind in KINDS.items()
        for i, task in enumerate(kind.TASKS)
        if task["split"] == split
    ]


@lru_cache(maxsize=None)
def _choices(lines: tuple[str, ...]) -> dict[int, int]:
    """For each total of words that whole sentences can reach, the first set that reaches it."""
    sizes = [len(x.split()) for x in lines]
    best: dict[int, tuple[int, int]] = {}
    for mask in range(1, 1 << len(lines)):
        total = sum(n for i, n in enumerate(sizes) if mask >> i & 1)
        key = (mask.bit_count(), mask)
        if total not in best or key < best[total]:
            best[total] = key
    return {total: mask for total, (_, mask) in best.items()}


def other_text(lines: list[str], length: int) -> str:
    """Whole sentences on other matters, as close to ``length`` words as they can come."""
    choices = _choices(tuple(lines))
    mask = choices[min(choices, key=lambda total: (abs(total - length), total))]
    return " ".join(x for i, x in enumerate(lines) if mask >> i & 1)

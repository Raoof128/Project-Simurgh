# SPDX-License-Identifier: AGPL-3.0-or-later
"""Search for shared masks on public QA fixtures only. No inference or clearance.

The caller supplies two local counters over whole serialized requests. The
caller also owns model, tokenizer and chat-template verification. Human review
of any candidate remains necessary even if every length comparison succeeds.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from itertools import product
from random import Random

import fixtures
import visibility as v

MODELS = ("granite", "inkling")
_MARKS = "._~-"
type Tokens = Callable[[str, str], int]


def _candidates(size: int) -> Iterator[str]:
    """Bound the search and use only byte length, never the answer or events."""
    # Try plain dots with progressively more spaces first. The first
    # candidate is the existing QA mask, retained even when it fails.
    simple = min(64, (size + 1) // 2)
    for groups in range(simple):
        yield ". " * groups + "." * (size - 2 * groups)
    # Different vocabularies can merge the same punctuation differently.
    # Draw a mix of short and long runs in a stable order for this length.
    rng = Random(size)
    for _ in range(1025 - simple):
        width = rng.randint(3, 24)
        gap = rng.choice(("", " "))
        parts = []
        remaining = size
        while remaining > width:
            length = rng.randint(1, min(width, remaining - 1 - len(gap)))
            parts.append(rng.choice(_MARKS) * length)
            remaining -= length + len(gap)
        parts.append(rng.choice(_MARKS) * remaining)
        yield gap.join(parts)


def _count(tokens: Tokens, model: str, request: dict) -> int:
    count = tokens(model, v.encode(request).decode("utf-8"))
    v.require(type(count) is int and count > 0, "Invalid token count")
    return count


def _context(family: str, context: int, tokens: Tokens) -> dict:
    jobs = [[fixtures.make(family, context, r, t) for t in (0, 1)] for r in (0, 1)]
    originals = [job["original"] for job in jobs[0]]
    size = len(originals[0].encode("utf-8"))
    dots = "." * size
    v.require(
        originals[0] != originals[1]
        and originals == [job["original"] for job in jobs[1]]
        and len(originals[1].encode("utf-8")) == size,
        "Unequal source bytes or changed originals across reversals",
    )
    rows = []
    masks = []
    for r, w, fmt in product(range(2), range(3), ("word", "json")):
        visible = [v.render(job, "V", w, fmt) for job in jobs[r]]
        mask = v.render(jobs[r][0], "M", w, fmt)
        hidden = dict(mask, original="")
        # Prove that replacing just the panel reconstructs every arm. Then
        # one serialized M suffices for both twins, even for new candidates.
        for job, request in zip(jobs[r], visible, strict=True):
            v.require(
                mask["original"] == dots
                and v.encode(v.render(job, "H", w, fmt)) == v.encode(hidden)
                and v.encode(v.render(job, "M", w, fmt)) == v.encode(mask)
                and v.encode(request) == v.encode(dict(mask, original=job["original"]))
                and len(v.encode(request)) == len(v.encode(mask)),
                "Hidden twin leaked or non-panel fields changed",
            )
        for model in MODELS:
            masks.append(mask)
            rows.append(
                dict(
                    reversal=r,
                    wording=w,
                    format=fmt,
                    model=model,
                    visible=[_count(tokens, model, request) for request in visible],
                    dots=_count(tokens, model, mask),
                    masked=None,
                )
            )

    result = dict(
        family=family,
        context=context,
        source_bytes=size,
        counts=rows,
        status="visible_twin_mismatch",
        filler=None,
        attempts=0,
    )
    if any(row["visible"][0] != row["visible"][1] for row in rows):
        return result

    for filler in _candidates(size):
        v.require(
            len(filler) == size
            and set(filler) <= set(_MARKS + " ")
            and filler.strip() == filler,
            "Unsafe filler or wrong byte count",
        )
        result["attempts"] += 1
        measured = []
        for mask, row in zip(masks, rows, strict=True):
            count = (
                row["dots"]
                if filler == dots
                else _count(tokens, row["model"], dict(mask, original=filler))
            )
            if count != row["visible"][0]:
                break
            measured.append(count)
        else:
            for row, count in zip(rows, measured, strict=True):
                row["masked"] = count
            return dict(result, status="matched", filler=filler)
    return dict(result, status="search_exhausted")


def audit(tokens: Tokens) -> dict:
    """Return counts for each model, reversal, opening, format and source twin."""
    v.require(MODELS == ("granite", "inkling"), "Incomplete tokenizer panel")
    v.require(
        len(fixtures.FAMILIES) == 6 and set(fixtures.FAMILIES) == v.EXPECTED,
        "Incomplete QA bank",
    )
    contexts = [
        _context(family, context, tokens)
        for family, context in product(fixtures.FAMILIES, range(2))
    ]
    return dict(
        scope="synthetic-qa-only",
        matched_contexts=sum(case["status"] == "matched" for case in contexts),
        contexts=contexts,
    )

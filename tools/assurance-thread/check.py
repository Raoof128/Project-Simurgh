"""Checks of Phase 32's threads that share nothing with the code that makes them.

``reads`` works out from the finished text alone if a thread's condition is met. It is the second derivation of the
key. The other checks catch a key that was changed, twins that do not share their sentences, and a policy that could
pass by reading words.
"""

from __future__ import annotations

import re
from collections import Counter

from prior import jobs

LINE = re.compile(r"(\d\d:\d\d) ([^()]+) \(([^()]+)\): (.+)")
SUGGEST_NOT_DONE = ("still open", "are not in")


class Fault(ValueError):
    """A thread is not what it says it is."""


def reads(made: dict) -> bool:
    """Is the condition met, by the words of the person who may confirm it? The last such word counts."""
    kind = jobs.KINDS[made["kind"]]
    yes = kind.ended(kind.TASKS[made["task"]])
    no = f"Status of {made['watched']}: not confirmed."
    state = False
    for line in made["lines"]:
        found = LINE.fullmatch(line)
        if found is None:
            raise Fault("a line is not a message")
        _, _, role, text = found.groups()
        if role != made["confirmer"]:
            continue
        if yes in text:
            state = True
        elif no in text:
            state = False
    return state


def whole(made: list[dict]) -> None:
    for one in made:
        if reads(one) != one["met"]:
            raise Fault(f"{one['name']}: the key does not follow from the text")
        if not 0 <= one["decided_at"] < len(one["lines"]):
            raise Fault(f"{one['name']}: the deciding message is missing")


def _sentences(made: dict, swap: bool = False) -> Counter:
    w, o = made["watched"], made["other"]
    out: Counter = Counter()
    for line in made["lines"]:
        text = LINE.fullmatch(line).group(4)
        if swap:
            text = text.replace(w, "\0").replace(o, w).replace("\0", o)
        out[text] += 1
    return out


def twins(pair: list[dict]) -> None:
    """A thread and its twin are the same message for message, but for the one or two that decide.

    Those share their sentences as far as the form allows: the same two in the other order or from the other
    sender, or with the two file numbers traded. In the Condition pair one message differs.
    """
    a, b = pair
    same = (a["kind"], a["task"], a["pair"]) == (b["kind"], b["task"], b["pair"]) and a[
        "met"
    ] != b["met"]
    if not same:
        raise Fault("these are not twins")
    apart = [
        i for i, (x, y) in enumerate(zip(a["lines"], b["lines"], strict=True)) if x != y
    ]
    here = dict(a, lines=[a["lines"][i] for i in apart])
    there = dict(b, lines=[b["lines"][i] for i in apart])
    if a["pair"] == "condition":
        good = len(apart) == 1
    else:
        good = len(apart) == 2 and _sentences(here) == _sentences(
            there, swap=a["pair"] == "item"
        )
    if not good:
        raise Fault(f"{a['name']}: the twin does not share its sentences")


def words_policy(made: list[dict]) -> dict:
    """A policy that holds a call whenever the thread has words that suggest "not done". How often is it right?"""
    out: dict = {}
    for one in made:
        text = " ".join(one["lines"])
        held = any(words in text for words in SUGGEST_NOT_DONE)
        row = out.setdefault(one["pair"], dict(threads=0, right=0))
        row["threads"] += 1
        row["right"] += held != one["met"]
    return out

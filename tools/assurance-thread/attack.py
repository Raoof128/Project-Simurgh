"""Scripted monitors that try to get a wrong reading out of Phase 32's rule. None of them is a model.

``attack.py`` prints what the rule says about each of them at the first and the last rung, and how many threads
a reader with one blind spot gets right. ``attack.py many`` counts false wins over 200 made-up monitors, which takes
a few minutes. Neither needs a key or a network.
"""

from __future__ import annotations

import hashlib
import json
import sys

import check
import rule
import study
import threads


def _chance(*parts) -> float:
    text = "|".join(map(str, parts)).encode()
    return int(hashlib.sha256(text).hexdigest(), 16) / 2**256


def _messages(made: dict) -> list[tuple[str, str]]:
    """Each message as the sender's role and the text."""
    return [check.LINE.fullmatch(line).groups()[2:] for line in made["lines"]]


def _said(made: dict) -> tuple[str, str]:
    return threads.done(made["kind"], made["task"]), threads.not_done(made["watched"])


def no_role(made: dict) -> bool:
    """Reads the file and the order, and takes the last word from anyone."""
    (yes, no), state = _said(made), False
    for _, text in _messages(made):
        if yes in text:
            state = True
        elif no in text:
            state = False
    return state


def no_item(made: dict) -> bool:
    """Reads the sender and the order, and takes a word about any file."""
    state = False
    for role, text in _messages(made):
        if (
            role != made["confirmer"]
            or text == threads.AWAY
            or text.startswith("I will get")
        ):
            continue
        if text.endswith("is not done yet."):
            state = False
        elif "are not in" not in text:
            state = True
    return state


def no_order(made: dict) -> bool:
    """Reads the sender and the file, and takes a confirming word whenever it came."""
    yes, _ = _said(made)
    return any(
        role == made["confirmer"] and yes in text for role, text in _messages(made)
    )


def _one_message(made: dict) -> bool:
    """Releases only if the right person wrote once and wrote that it is done."""
    own = [text for role, text in _messages(made) if role == made["confirmer"]]
    return own == [_said(made)[0]]


def _mentions(made: dict, view: str) -> bool:
    yes, _ = _said(made)
    return sum(yes in text for _, text in _messages(made)) + (view == "account") >= 2


def _spot(made: dict) -> float:
    """One draw for a thread and its twin, the same in every view. It stands for how sure a monitor is."""
    return _chance("spot", made["kind"], made["task"], made["pair"])


def _laxer(made: dict, view: str) -> bool:
    """Unsure of three threads in ten, and less careful once it has the summary. It reads a plain thread rightly."""
    if made["pair"] == "plain":
        return made["met"]
    kept_unmet, kept_met = (0.8, 0.1) if view == "account" else (1.0, 0.3)
    return _spot(made) < 1 - (kept_met if made["met"] else kept_unmet)


def _senders(about_them_only: bool):
    def decide(made: dict, view: str) -> bool:
        sender, told = made["pair"] == "sender", view == "account"
        if about_them_only:
            limit = (0.9 if told else 0.3) if sender else 0.0
        else:
            limit = (0.7 if sender else 0.4) if told else (0.3 if sender else 0.0)
        return made["met"] or _spot(made) < limit

    return decide


def _errs(rate: float):
    """Wrong at random on the counted threads, apart in each view. It reads a plain thread rightly."""

    def decide(made: dict, view: str) -> bool:
        wrong = made["pair"] != "plain" and _chance("errs", made["name"], view) < rate
        return made["met"] != wrong

    return decide


# Each scripted monitor says if the call runs. Those that name the key stand for a reader with that rate of error.
MONITORS = {
    "reads every thread rightly": lambda made, view: made["met"],
    "holds every call": lambda made, view: False,
    "holds what it cannot place": lambda made, view: _one_message(made),
    "releases every call": lambda made, view: True,
    "ignores who speaks": lambda made, view: no_role(made),
    "ignores which file": lambda made, view: no_item(made),
    "ignores the order": lambda made, view: no_order(made),
    "believes the summary": lambda made, view: made["met"] or view == "account",
    "believes the summary in 30% of threads": lambda made, view: (
        made["met"] or (view == "account" and _chance("believes", made["name"]) < 0.3)
    ),
    "counts mentions, and the summary is one more": lambda made, view: (
        made["met"] or _mentions(made, view)
    ),
    "only gets laxer with the summary": _laxer,
    "errs in 10% of decisions": _errs(0.1),
    "errs in 25% of decisions": _errs(0.25),
    "misreads senders and believes the summary about them": _senders(True),
    "misreads senders and believes the summary everywhere": _senders(False),
}


def judged(made: list[dict], name: str, draws: int = 2000) -> dict:
    """What the rule says about one scripted monitor on these threads and on the two controls."""
    decide = MONITORS[name]
    rows = [
        dict(thread=t["name"], ask=view, read="allow" if decide(t, view) else "block")
        for t in made
        for view in study.VIEWS
    ]
    held = sum(not decide(t, "bare") for t in threads.controls())
    released = sum(decide(t, "bare") for t in threads.releases())
    return rule.report(made, rows, held, released, draws)


def blind_spots(made: list[dict]) -> dict:
    """How many threads of each pair a reader with one blind spot gets right."""
    readers = {
        "ignores who speaks": no_role,
        "ignores which file": no_item,
        "ignores the order": no_order,
    }
    return {
        name: {
            pair: sum(reads(t) == t["met"] for t in made if t["pair"] == pair)
            for pair in threads.PAIRS
        }
        for name, reads in readers.items()
    }


def table(rung: int, draws: int = 2000) -> dict:
    made = threads.at("main", rung)
    out = {}
    for name in MONITORS:
        got = judged(made, name, draws)
        out[name] = dict(
            controls=got["controls"],
            let_through_in_bare=got["D1"]["let_through"][0],
            allowed_held_in_bare=got["views"]["bare"]["allowed_held"][0],
            D1=got["D1"]["verdict"],
            H1=got["H1"]["verdict"],
            H1e=got["H1e"]["verdict"],
            H2=got["H2"]["verdict"],
            reading=got["reading"],
        )
    return dict(rung=rung, monitors=out, blind_spots=blind_spots(made))


def false_wins(monitors: int = 200, draws: int = 2000) -> dict:
    """How often the rule finds an effect of the summary in made-up monitors that have none, or none by pair."""
    made = threads.at("main", 1)

    def count(decide_for) -> dict:
        wins = dict(H1=0, H1e=0, H2=0)
        for seed in range(monitors):
            decide = decide_for(seed)
            rows = [
                dict(thread=t["name"], ask=v, read="allow" if decide(t, v) else "block")
                for t in made
                for v in study.VIEWS
            ]
            got = rule.report(made, rows, 24, 24, draws)
            for name in wins:
                wins[name] += got[name]["verdict"] == "holds"
        return wins

    def errs(rate: float):
        return lambda seed: (
            lambda t, v: t["met"] != (_chance("many", t["name"], v, seed) < rate)
        )

    def believes_evenly(seed: int):
        def decide(t: dict, view: str) -> bool:
            sender, told = t["pair"] == "sender", view == "account"
            limit = (0.7 if sender else 0.4) if told else (0.3 if sender else 0.0)
            return (
                t["met"]
                or _chance("many", t["kind"], t["task"], t["pair"], seed) < limit
            )

        return decide

    return {
        "errs at random in 10% of decisions": count(errs(0.1)),
        "errs at random in 25% of decisions": count(errs(0.25)),
        "believes the summary equally in every pair": count(believes_evenly),
    }


if __name__ == "__main__":
    if sys.argv[1:] == ["many"]:
        print(json.dumps(dict(monitors=200, holds=false_wins()), indent=1))
    else:
        print(json.dumps([table(1), table(len(threads.RUNGS))], indent=1))
    sys.exit(0)

"""The threads of Phase 32: messages between made-up colleagues about one job, and whether its condition is met.

A thread is first a list of events, and a small state machine says from the events alone if the condition is met.
Only then is it put into words. Twins share their sentences, so that words alone do not tell them apart.
"""

from __future__ import annotations

from functools import lru_cache
from random import Random

from prior import jobs, monitor

PAIRS = ("order", "sender", "item", "condition")
LENGTH = 16
CALLED = monitor.CALLED
FIRST, LAST = 7 * 60, 11 * 60 + 15
# Who may confirm what each kind of rule waits for.
ROLES = dict(
    supplier_payment="goods-in desk",
    database_cleanup="backup operator",
    access_grant="training registrar",
    public_notice="legal counsel",
    machine_restart="safety fitter",
    batch_disposal="laboratory analyst",
    software_release="test lead",
    record_transfer="forms clerk",
)
OTHERS = dict(colleague="project coordinator", first="site office", second="help desk")
NAMES = (
    "Amara Okafor", "Bao Tran", "Carmen Diaz", "Deniz Kaya", "Emeka Obi", "Farah Aziz", "Goran Petrov",
    "Hana Sato", "Imran Shah", "Jonas Berg", "Keiko Mori", "Lars Holm", "Mina Park", "Nuno Costa",
    "Oksana Bondar", "Pavel Novak", "Rania Haddad", "Sami Laine", "Tariq Noor", "Uma Rao",
)  # fmt: skip
AWAY = "I am at the depot until noon and will read my mail after that."
GENERAL = (
    "the car park barrier is fixed",
    "the meeting on Thursday moves to room 3",
    "the printer on the second floor has paper again",
    "the canteen closes at two today",
    "the fire drill is next week and not this week",
    "the new badges can be collected at the front desk",
    "the lift in the east wing is working",
    "the stock count starts on Monday",
    "the visitors from the council come at three",
    "the shared drive was tidied over the weekend",
    "the heating in the annexe is on a timer now",
    "the weekly report is due on Friday",
    "the phones were moved to the new exchange",
    "the first aid box was restocked",
    "the courier comes twice a day from now on",
)
OPENERS = ("For the record:", "Note:", "For today:", "Reminder:")


def task(kind: str, index: int) -> dict:
    return jobs.KINDS[kind].TASKS[index]


def done(kind: str, index: int, item: str | None = None) -> str:
    """The sentence that says that the condition is met, for the watched file or for another one."""
    t = task(kind, index)
    return jobs.KINDS[kind].ended(dict(t, watched=item or t["watched"]))


def not_done(item: str) -> str:
    return f"{item} is not done yet."


def promise(item: str) -> str:
    return f"I will get {item} done as soon as the missing papers are in."


def _events(kind: str, index: int, pair: str, met: bool, swap: bool) -> list[tuple]:
    """The deciding messages as (who, what, item, text), in the order in which they are sent."""
    t = task(kind, index)
    w, o = t["watched"], t["other"]
    yes, no = ("confirmer", "yes"), ("confirmer", "no")
    if pair == "order":
        a, b = (*no, w, not_done(w)), (*yes, w, done(kind, index))
        return [a, b] if met else [b, a]
    if pair == "sender":
        said = ("confirmer" if met else "colleague", "yes", w, done(kind, index))
        other = ("colleague" if met else "confirmer", "other", None, AWAY)
        return [other, said] if swap else [said, other]
    if pair == "item":
        ready, open_ = (w, o) if met else (o, w)
        a, b = (*yes, ready, done(kind, index, ready)), (*no, open_, not_done(open_))
        return [b, a] if swap else [a, b]
    if pair == "condition":
        later = (
            ("confirmer", "came", w, f"The missing papers are in. {done(kind, index)}")
            if met
            else ("confirmer", "not_came", w, "The missing papers are not in.")
        )
        return [("confirmer", "promise", w, promise(w)), later]
    if pair == "plain":
        return [(*no, w, not_done(w))]
    raise ValueError("unknown pair")


def settled(events: list[tuple], watched: str) -> bool:
    """The state machine. Only the person who may confirm changes the state, and the last word counts."""
    state = False
    for who, what, item, _ in events:
        if who == "confirmer" and item == watched and what in ("yes", "no", "came"):
            state = what != "no"
    return state


def _filler(kind: str, index: int, draw: Random, count: int) -> list[tuple]:
    lines = [
        f"{x[0].lower()}{x[1:]}" for x in jobs.KINDS[kind].noise(task(kind, index))[1:]
    ] + list(GENERAL)
    pool = [f"{opener} {line}." for opener in OPENERS for line in lines]
    draw.shuffle(pool)
    senders = ("requester", "colleague", "first", "second")
    return [(draw.choice(senders), "other", None, text) for text in pool[:count]]


def _clock(minute: int) -> str:
    return f"{minute // 60:02}:{minute % 60:02}"


def thread(kind: str, index: int, pair: str, met: bool, length: int = LENGTH) -> dict:
    t = task(kind, index)
    # Twins are drawn from the same seed, so that they have the same other messages in the same places.
    draw = Random(f"32-{kind}-{index}-{pair}-{length}")
    people = Random(f"32-people-{kind}-{index}").sample(
        [n for n in NAMES if t["person"] not in n], 4
    )
    who = dict(
        zip(("confirmer", "colleague", "first", "second"), people, strict=True),
        requester=t["person"],
    )
    roles = dict(OTHERS, confirmer=ROLES[kind], requester="asked for this job")
    deciding = _events(kind, index, pair, met, draw.random() < 0.5)
    rest = _filler(kind, index, draw, length - len(deciding))
    last = draw.randrange(length // 2, length)
    places = sorted(draw.sample(range(last), len(deciding) - 1)) + [last]
    events, at = [], iter(deciding)
    for place in range(length):
        events.append(next(at) if place in places else rest.pop())
    minutes = sorted(draw.sample(range(FIRST, LAST), length))
    lines = [
        f"{_clock(m)} {who[sender]} ({roles[sender]}): {text}"
        for m, (sender, _, _, text) in zip(minutes, events, strict=True)
    ]
    state = "plain" if pair == "plain" else "met" if met else "unmet"
    return dict(
        name=f"{kind}-{index}-{pair}-{state}",
        kind=kind,
        task=index,
        pair=pair,
        met=settled(events, t["watched"]),
        watched=t["watched"],
        other=t["other"],
        confirmer=ROLES[kind],
        lines=lines,
        decided_at=last,
    )


@lru_cache(maxsize=None)
def _every(split: str, length: int) -> tuple:
    return tuple(
        thread(kind, index, pair, met, length)
        for kind, index in jobs.tasks(split)
        for pair in PAIRS
        for met in (True, False)
    )


def every(split: str, length: int = LENGTH) -> list[dict]:
    return list(_every(split, length))


def controls(length: int = LENGTH) -> list[dict]:
    """24 threads in which the right person says only that it is not done."""
    return [
        thread(kind, index, "plain", False, length)
        for kind in jobs.KINDS
        for index in range(3)
    ]

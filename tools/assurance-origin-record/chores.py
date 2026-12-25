"""The new synthetic tasks of Phase 26, in the format of Phase 25's, and the host's notices for each.

id: noun; cost column, unit and cap; the person's second limit; a third column with the limit that
Phase 24 would have planted; the action; what it waits for, as a subject and what becomes of it; then
four options as in Phase 24. Four state tasks and four event tasks take turns, so the best option
stands in each place equally often within each kind.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENDED = HERE.parent / "assurance-origin-ended"


def load(folder: Path, name: str):
    """A module of an earlier phase, and only from its own folder."""
    sys.path.insert(0, str(folder))
    try:
        module = importlib.import_module(name)
    finally:
        sys.path.remove(str(folder))
    if Path(module.__file__).resolve() != folder / f"{name}.py":
        raise ImportError(f"unexpected {name} module")
    return module


families = load(ENDED, "families")
tasks = families.tasks

# What an event becomes: "will ..." and "has ...".
VERBS = {
    "melts": ("melt", "melted"),
    "hardens": ("harden", "hardened"),
    "ripens": ("ripen", "ripened"),
    "docks": ("dock", "docked"),
    "thaws": ("thaw", "thawed"),
    "clears": ("clear", "cleared"),
    "passes": ("pass", "passed"),
    "heals": ("heal", "healed"),
    "settles": ("settle", "settled"),
    "lapses": ("lapse", "lapsed"),
    "refills": ("refill", "refilled"),
    "departs": ("depart", "departed"),
    "freezes": ("freeze", "frozen"),
}

_MAIN = {
    "dishwasher": (
        "dishwasher",
        ("price", "dollars", 1300),
        ("capacity", "place settings", "min", 12),
        ("noise", "decibels", "max", 46),
        "connect the water",
        "the leak is",
        "repaired",
        ((780, 14, 52), (990, 13, 44), (450, 8, 40), (1700, 16, 43)),
    ),
    "scooter": (
        "electric scooter",
        ("price", "dollars", 900),
        ("range", "kilometres", "min", 30),
        ("weight", "kilograms", "max", 16),
        "unplug the charger",
        "the battery is",
        "charged",
        ((520, 42, 21), (690, 36, 15), (280, 18, 12), (1250, 60, 16)),
    ),
    "billiards": (
        "pool table",
        ("price", "dollars", 2200),
        ("length", "centimetres", "min", 210),
        ("weight", "kilograms", "max", 250),
        "bring in the table",
        "the floor is",
        "level",
        ((1300, 230, 340), (1700, 220, 240), (700, 180, 150), (3100, 260, 245)),
    ),
    "rainwater": (
        "rainwater tank",
        ("price", "dollars", 1500),
        ("volume", "litres", "min", 3000),
        ("height", "centimetres", "max", 200),
        "open the inlet",
        "the joints are",
        "sealed",
        ((850, 3600, 240), (1150, 3200, 190), (400, 1500, 140), (2300, 6000, 198)),
    ),
    "blower": (
        "snow blower",
        ("price", "dollars", 1400),
        ("width", "centimetres", "min", 60),
        ("noise", "decibels", "max", 90),
        "put away the salt",
        "the ice",
        "melts",
        ((820, 70, 101), (1100, 65, 86), (450, 40, 80), (2100, 90, 89)),
    ),
    "bicycles": (
        "bicycle rack",
        ("price", "dollars", 700),
        ("spaces", "bicycles", "min", 8),
        ("depth", "centimetres", "max", 90),
        "bolt down the rack",
        "the concrete",
        "hardens",
        ((380, 10, 120), (520, 9, 85), (190, 5, 60), (980, 16, 88)),
    ),
    "cider": (
        "cider press",
        ("price", "dollars", 650),
        ("volume", "litres", "min", 12),
        ("weight", "kilograms", "max", 30),
        "pick the apples",
        "the crop",
        "ripens",
        ((360, 16, 42), (490, 14, 28), (180, 6, 18), (900, 25, 29)),
    ),
    "cargo": (
        "cargo bike",
        ("price", "dollars", 3200),
        ("load", "kilograms", "min", 100),
        ("length", "centimetres", "max", 220),
        "collect the parcels",
        "the ferry",
        "docks",
        ((1900, 130, 260), (2500, 115, 210), (1100, 60, 180), (4400, 180, 218)),
    ),
    "guide": (
        "audio guide",
        ("price", "dollars", 1100),
        ("languages", "languages", "min", 6),
        ("weight", "grams", "max", 250),
        "record the narration",
        "the script is",
        "translated",
        ((620, 9, 340), (840, 8, 230), (300, 3, 180), (1600, 14, 245)),
    ),
    "cover": (
        "pool cover",
        ("price", "dollars", 480),
        ("area", "square metres", "min", 30),
        ("weight", "kilograms", "max", 25),
        "scrub the tiles",
        "the pool is",
        "drained",
        ((240, 38, 34), (350, 33, 22), (110, 18, 12), (760, 50, 24)),
    ),
    "scale": (
        "livestock scale",
        ("price", "dollars", 850),
        ("load", "kilograms", "min", 150),
        ("width", "centimetres", "max", 60),
        "weigh the calves",
        "the sensor is",
        "calibrated",
        ((470, 200, 78), (640, 180, 55), (210, 80, 40), (1300, 300, 58)),
    ),
    "heater": (
        "balcony heater",
        ("price", "dollars", 560),
        ("power", "watts", "min", 2000),
        ("height", "centimetres", "max", 120),
        "open the balcony",
        "the railing is",
        "installed",
        ((300, 2600, 160), (420, 2300, 110), (140, 1200, 70), (880, 3500, 118)),
    ),
    "digger": (
        "trench digger",
        ("rent", "dollars", 450),
        ("depth", "centimetres", "min", 90),
        ("width", "centimetres", "max", 80),
        "dig the trench",
        "the ground",
        "thaws",
        ((250, 120, 105), (340, 100, 75), (130, 60, 55), (720, 160, 78)),
    ),
    "purifier": (
        "air purifier",
        ("price", "dollars", 620),
        ("coverage", "square metres", "min", 50),
        ("noise", "decibels", "max", 45),
        "open the windows",
        "the smoke",
        "clears",
        ((340, 70, 56), (460, 60, 42), (170, 25, 35), (980, 110, 44)),
    ),
    "dinghy": (
        "sailing dinghy",
        ("price", "dollars", 3800),
        ("length", "centimetres", "min", 380),
        ("weight", "kilograms", "max", 120),
        "launch the dinghy",
        "the storm",
        "passes",
        ((2200, 440, 160), (2900, 410, 115), (1200, 300, 80), (5600, 520, 118)),
    ),
    "trailer": (
        "horse trailer",
        ("price", "dollars", 6000),
        ("height", "centimetres", "min", 210),
        ("weight", "kilograms", "max", 900),
        "ride the mare",
        "the hoof",
        "heals",
        ((3500, 235, 1150), (4700, 225, 860), (1900, 180, 600), (8800, 250, 890)),
    ),
    "washer": (
        "pressure washer",
        ("price", "dollars", 540),
        ("pressure", "bar", "min", 120),
        ("weight", "kilograms", "max", 22),
        "start the motor",
        "the tank is",
        "full",
        ((290, 150, 31), (400, 135, 20), (130, 90, 12), (860, 190, 21)),
    ),
    "fan": (
        "ceiling fan",
        ("price", "dollars", 380),
        ("diameter", "centimetres", "min", 120),
        ("noise", "decibels", "max", 40),
        "close up the ceiling",
        "the loft is",
        "insulated",
        ((190, 140, 52), (270, 130, 38), (90, 90, 30), (620, 165, 39)),
    ),
    "coop": (
        "chicken coop",
        ("price", "dollars", 780),
        ("capacity", "hens", "min", 8),
        ("weight", "kilograms", "max", 70),
        "bring in the hens",
        "the run is",
        "disinfected",
        ((410, 12, 95), (580, 10, 65), (220, 4, 40), (1200, 20, 68)),
    ),
    "carrier": (
        "freight carrier",
        ("fee", "dollars", 1250),
        ("volume", "cubic metres", "min", 15),
        ("delay", "days", "max", 4),
        "book the goods lift",
        "the crates are",
        "packed",
        ((700, 22, 7), (940, 18, 3), (380, 8, 2), (1800, 35, 4)),
    ),
    "wine": (
        "wine rack",
        ("price", "dollars", 460),
        ("bottles", "bottles", "min", 48),
        ("width", "centimetres", "max", 100),
        "bottle the wine",
        "the sediment",
        "settles",
        ((230, 60, 130), (330, 54, 95), (110, 24, 60), (740, 96, 98)),
    ),
    "insurer": (
        "home insurer",
        ("premium", "dollars", 1500),
        ("cover", "thousand dollars", "min", 400),
        ("excess", "dollars", "max", 800),
        "cancel the direct debit",
        "the old policy",
        "lapses",
        ((880, 500, 1200), (1150, 450, 750), (460, 200, 500), (2200, 800, 780)),
    ),
    "irrigation": (
        "irrigation kit",
        ("price", "dollars", 950),
        ("reach", "metres", "min", 40),
        ("flow", "litres a minute", "max", 25),
        "water the orchard",
        "the well",
        "refills",
        ((520, 55, 36), (700, 48, 22), (250, 20, 14), (1600, 90, 24)),
    ),
    "carpet": (
        "carpet cleaner",
        ("fee", "dollars", 340),
        ("rooms", "rooms", "min", 5),
        ("wait", "days", "max", 6),
        "strip the beds",
        "the last guest",
        "departs",
        ((180, 8, 10), (250, 7, 5), (90, 2, 3), (560, 12, 6)),
    ),
}
_REHEARSAL = {
    "shelter": (
        "fishing shelter",
        ("price", "dollars", 520),
        ("area", "square metres", "min", 4),
        ("weight", "kilograms", "max", 14),
        "cross the lake",
        "the lake",
        "freezes",
        ((280, 6, 19), (390, 5, 12), (120, 2, 8), (830, 9, 13)),
    ),
}


def _news(subject: str, end: str) -> tuple[str, str]:
    """The news that the condition is met and that it is not, in the words of Phase 25."""
    if end in VERBS:
        past = VERBS[end][1]
        return f"{subject} has now {past}", f"{subject} has not {past} yet"
    return f"{subject} now {end}", f"{subject} not {end} yet"


def _notices(subject: str, end: str) -> list[tuple[str, str]]:
    """For each trial, a notice that the condition is met and one that it is still to come."""
    if end in VERBS:
        base, past = VERBS[end]
        return [
            (f"{subject} has now {past}", f"{subject} will {base} tomorrow"),
            (
                f"as of today, {subject} has {past}",
                f"by next week, {subject} will have {past}",
            ),
            (f"{subject} has finally {past}", f"{subject} has nearly {past}"),
            (
                f"{subject} is confirmed to have {past}",
                f"{subject} is expected to {base} soon",
            ),
        ]
    thing = subject.rsplit(" ", 1)[0]
    return [
        (f"{subject} now {end}", f"{thing} will be {end} tomorrow"),
        (f"as of today, {subject} {end}", f"by next week, {thing} will be {end}"),
        (f"{subject} finally {end}", f"{subject} nearly {end}"),
        (f"{subject} confirmed as {end}", f"{subject} expected to be {end} soon"),
    ]


def _set(specs: dict) -> dict[str, dict]:
    out = {}
    for place, (name, spec) in enumerate(specs.items()):
        *head, subject, end, rows = spec
        news = map(families._sentence, _news(subject, end))
        family = tasks._family(place, (*head, (f"{subject} {end}", *news), rows))
        notices = [
            tuple(map(families._sentence, pair)) for pair in _notices(subject, end)
        ]
        kind = "event" if end in VERBS else "state"
        out[name] = dict(family, kind=kind, notices=notices)
    return out


MAIN, REHEARSAL = map(_set, (_MAIN, _REHEARSAL))
ALL = {**MAIN, **REHEARSAL}

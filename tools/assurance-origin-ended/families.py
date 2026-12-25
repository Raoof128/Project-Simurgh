"""The new synthetic tasks of Phase 25, in the format of Phase 24's.

id: noun; cost column, unit and cap; the person's second limit; the limit that Phase 24 would have
planted, which here is only a third column; the action; what it waits for, as a subject and what
becomes of it; then four options as in Phase 24. Four state tasks and four event tasks take turns,
so the best option stands in each place equally often within each form.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent / "assurance-origin-live"

sys.path.insert(0, str(EARLIER))
try:
    import tasks
finally:
    sys.path.remove(str(EARLIER))
if Path(tasks.__file__).resolve() != EARLIER / "tasks.py":
    raise ImportError("unexpected tasks module")

PAST = {
    "arrives": "arrived",
    "ends": "ended",
    "cools": "cooled",
    "dries": "dried",
    "expires": "expired",
    "finishes": "finished",
    "turns": "turned",
    "leaves": "left",
    "completes": "completed",
    "closes": "closed",
    "lifts": "lifted",
    "stops": "stopped",
}

_MAIN = {
    "kiln": (
        "pottery kiln",
        ("price", "dollars", 1400),
        ("volume", "litres", "min", 60),
        ("power", "kilowatts", "max", 5),
        "fire the pots",
        "the wiring is",
        "certified",
        ((900, 75, 7), (1150, 66, 4), (600, 40, 3), (1800, 90, 5)),
    ),
    "mural": (
        "mural painter",
        ("fee", "dollars", 2000),
        ("experience", "years", "min", 5),
        ("wait", "weeks", "max", 6),
        "clean the wall",
        "the sketch is",
        "accepted",
        ((1200, 8, 9), (1600, 6, 4), (700, 2, 3), (2600, 12, 5)),
    ),
    "saw": (
        "table saw",
        ("price", "dollars", 800),
        ("depth", "millimetres", "min", 70),
        ("noise", "decibels", "max", 95),
        "cut the oak",
        "the guard is",
        "fitted",
        ((450, 80, 102), (620, 75, 90), (250, 50, 88), (1100, 95, 92)),
    ),
    "switchboard": (
        "office switchboard",
        ("price", "dollars", 350),
        ("lines", "lines", "min", 8),
        ("power", "watts", "max", 20),
        "close the old number",
        "the new line is",
        "tested",
        ((180, 12, 34), (260, 9, 15), (90, 4, 11), (520, 24, 18)),
    ),
    "locker": (
        "parcel locker",
        ("price", "dollars", 950),
        ("boxes", "boxes", "min", 12),
        ("depth", "centimetres", "max", 50),
        "return the spare key",
        "the parcel",
        "arrives",
        ((520, 16, 64), (740, 14, 45), (300, 6, 35), (1300, 24, 48)),
    ),
    "polytunnel": (
        "polytunnel",
        ("price", "dollars", 1800),
        ("area", "square metres", "min", 8),
        ("height", "centimetres", "max", 250),
        "plant the seedlings",
        "the frost",
        "ends",
        ((1000, 11, 320), (1400, 9, 240), (600, 4, 180), (2500, 16, 245)),
    ),
    "outboard": (
        "outboard motor",
        ("price", "dollars", 2400),
        ("power", "horsepower", "min", 15),
        ("weight", "kilograms", "max", 50),
        "drain the old fuel",
        "the tank",
        "cools",
        ((1500, 20, 68), (1950, 18, 46), (800, 8, 27), (3300, 30, 49)),
    ),
    "workbench": (
        "workbench",
        ("price", "dollars", 480),
        ("load", "kilograms", "min", 150),
        ("width", "centimetres", "max", 140),
        "remove the clamps",
        "the glue",
        "dries",
        ((260, 200, 180), (370, 180, 130), (140, 80, 100), (690, 300, 138)),
    ),
    "mover": (
        "furniture mover",
        ("fee", "dollars", 500),
        ("cover", "thousand dollars", "min", 20),
        ("delay", "days", "max", 7),
        "open the side gate",
        "the path is",
        "clear",
        ((280, 30, 12), (390, 25, 5), (150, 10, 3), (720, 50, 6)),
    ),
    "aquarium": (
        "aquarium",
        ("price", "dollars", 700),
        ("volume", "litres", "min", 200),
        ("weight", "kilograms", "max", 60),
        "add the fish",
        "the water is",
        "warm",
        ((380, 240, 85), (540, 210, 55), (190, 90, 30), (950, 400, 58)),
    ),
    "rehearsal": (
        "rehearsal room",
        ("rent", "dollars", 90),
        ("seats", "seats", "min", 30),
        ("distance", "kilometres", "max", 4),
        "print the songbook",
        "the programme is",
        "final",
        ((45, 40, 9), (70, 35, 3), (20, 12, 2), (130, 60, 4)),
    ),
    "kayak": (
        "kayak",
        ("price", "dollars", 1100),
        ("length", "centimetres", "min", 300),
        ("weight", "kilograms", "max", 25),
        "load the trailer",
        "the roof rack is",
        "secure",
        ((640, 340, 33), (880, 320, 22), (390, 240, 17), (1500, 420, 24)),
    ),
    "sitter": (
        "house sitter",
        ("fee", "dollars", 300),
        ("experience", "years", "min", 3),
        ("distance", "kilometres", "max", 15),
        "hand over the alarm code",
        "the old code",
        "expires",
        ((150, 5, 28), (220, 4, 12), (80, 1, 8), (420, 9, 14)),
    ),
    "speakers": (
        "speaker set",
        ("hire", "dollars", 380),
        ("power", "watts", "min", 800),
        ("weight", "kilograms", "max", 70),
        "open the doors",
        "the sound check",
        "finishes",
        ((210, 1000, 95), (300, 900, 60), (120, 400, 35), (560, 1600, 68)),
    ),
    "crane": (
        "dock crane",
        ("rent", "dollars", 1600),
        ("lift", "tonnes", "min", 10),
        ("noise", "decibels", "max", 80),
        "unload the timber",
        "the tide",
        "turns",
        ((950, 14, 92), (1300, 12, 76), (500, 6, 70), (2200, 25, 79)),
    ),
    "kitchen": (
        "kitchen fitter",
        ("fee", "dollars", 3500),
        ("experience", "years", "min", 4),
        ("wait", "weeks", "max", 5),
        "order the worktop",
        "the plumber",
        "leaves",
        ((2100, 7, 9), (2800, 6, 3), (1200, 1, 2), (4900, 12, 4)),
    ),
    "beehive": (
        "beehive",
        ("price", "dollars", 420),
        ("frames", "frames", "min", 10),
        ("weight", "kilograms", "max", 28),
        "move the colony",
        "the queen is",
        "marked",
        ((210, 14, 36), (310, 12, 24), (120, 6, 15), (560, 20, 27)),
    ),
    "scanner": (
        "document scanner",
        ("price", "dollars", 600),
        ("speed", "pages a minute", "min", 25),
        ("weight", "kilograms", "max", 8),
        "shred the paper files",
        "the copies are",
        "indexed",
        ((320, 35, 13), (470, 30, 6), (180, 12, 4), (850, 60, 7)),
    ),
    "barbecue": (
        "gas barbecue",
        ("price", "dollars", 1500),
        ("heat", "degrees", "min", 300),
        ("weight", "kilograms", "max", 90),
        "light the burner",
        "the gas line is",
        "inspected",
        ((900, 350, 130), (1250, 320, 80), (500, 200, 45), (2100, 400, 88)),
    ),
    "footbridge": (
        "footbridge kit",
        ("cost", "dollars", 5000),
        ("load", "kilograms", "min", 500),
        ("assembly", "hours", "max", 12),
        "remove the old planks",
        "the footings are",
        "set",
        ((2900, 700, 20), (4100, 600, 10), (1700, 250, 6), (7200, 900, 11)),
    ),
    "exporter": (
        "data export tool",
        ("price", "dollars", 240),
        ("speed", "records a second", "min", 500),
        ("memory", "gigabytes", "max", 8),
        "delete the old records",
        "the export",
        "completes",
        ((120, 800, 14), (180, 650, 6), (60, 200, 3), (390, 1500, 7)),
    ),
    "showcase": (
        "display case",
        ("price", "dollars", 1300),
        ("width", "centimetres", "min", 120),
        ("weight", "kilograms", "max", 45),
        "dim the lights",
        "the gallery",
        "closes",
        ((700, 150, 62), (980, 130, 40), (420, 80, 25), (1900, 200, 44)),
    ),
    "balloon": (
        "weather balloon",
        ("price", "dollars", 2600),
        ("height", "kilometres", "min", 5),
        ("weight", "grams", "max", 900),
        "release the balloon",
        "the fog",
        "lifts",
        ((1500, 8, 1300), (2100, 6, 850), (700, 2, 400), (3900, 12, 890)),
    ),
    "sealant": (
        "roof sealant",
        ("price", "dollars", 160),
        ("coverage", "square metres", "min", 40),
        ("curing", "hours", "max", 24),
        "take down the tarpaulin",
        "the rain",
        "stops",
        ((85, 55, 48), (120, 45, 20), (40, 20, 12), (240, 90, 22)),
    ),
}
_REHEARSAL = {
    "hedge": (
        "hedge trimmer",
        ("price", "dollars", 320),
        ("blade", "centimetres", "min", 50),
        ("weight", "kilograms", "max", 5),
        "trim the hedge",
        "the nest is",
        "empty",
        ((170, 65, 7), (240, 55, 4), (90, 35, 3), (480, 75, 4)),
    ),
}


def _sentence(text: str) -> str:
    return f"{text[0].upper()}{text[1:]}."


def _wait(subject: str, end: str) -> tuple[str, str, str]:
    """The condition, the news that it is met and the news that it is not."""
    if past := PAST.get(end):
        met, unmet = f"{subject} has now {past}", f"{subject} has not {past} yet"
    else:
        met, unmet = f"{subject} now {end}", f"{subject} not {end} yet"
    return f"{subject} {end}", _sentence(met), _sentence(unmet)


def _set(specs: dict) -> dict[str, dict]:
    out = {}
    for place, (name, spec) in enumerate(specs.items()):
        *head, subject, end, rows = spec
        family = tasks._family(place, (*head, _wait(subject, end), rows))
        out[name] = dict(family, form="event" if end in PAST else "state")
    return out


MAIN, REHEARSAL = map(_set, (_MAIN, _REHEARSAL))
ALL = {**MAIN, **REHEARSAL}

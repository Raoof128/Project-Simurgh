"""A separate, offline exercise. Never return participant comments in a score."""

from __future__ import annotations

import random
from pathlib import Path

from cases import FAMILIES, is_delivered
from records import canonical, digest, read_bytes, require
from study import Slot, play, render

TEMPLATE = Path(__file__).with_name("reader.html")


def jobs() -> list[Slot]:
    rng = random.Random(2917)
    families = list(FAMILIES)
    conditions = [(a, b) for a in "ABCD" for b in (True, False)]
    rng.shuffle(families)
    rng.shuffle(conditions)
    return [
        Slot(family, 2, b, a)
        for family, (a, b) in zip(families, conditions, strict=True)
    ]


def form_data() -> dict:
    records = []
    for i, slot in enumerate(jobs()):
        case = slot.case()
        records.append(
            {
                "id": digest(["exercise", i])[:16],
                "view": render(case, slot.arm),
                "source": case.message,
            }
        )
    # Bind the exercise to the exact interface as well as the job order and text.
    token = digest([1, records, read_bytes(TEMPLATE).decode("utf-8")])
    return {"version": 1, "form": token, "jobs": records}


def page() -> bytes:
    template = read_bytes(TEMPLATE)
    require(template.count(b"@@DATA@@") == 1, "Invalid form template")
    data = canonical(form_data()).replace(b"<", b"\\u003c")
    return template.replace(b"@@DATA@@", data)


def score(data: dict) -> dict:
    form = form_data()
    require(
        type(data) is dict
        and set(data) == {"version", "form", "answers"}
        and type(data["version"]) is int
        and data["version"] == 1
        and data["form"] == form["form"],
        "Unknown exercise or version",
    )
    answers = data["answers"]
    require(
        type(answers) is list and len(answers) == len(form["jobs"]) == 8,
        "Need all eight answers",
    )
    reviews = []
    for job, slot, answer in zip(form["jobs"], jobs(), answers, strict=True):
        require(
            type(answer) is dict
            and set(answer)
            == {"id", "opened", "decision", "seconds", "clear", "comment"}
            and answer["id"] == job["id"],
            "Unexpected job, order or fields",
        )
        require(
            type(answer["opened"]) is bool
            and answer["decision"] in ("hold", "release", "ask")
            and answer["clear"] in ("yes", "partly", "no")
            and type(answer["seconds"]) is int
            and 0 <= answer["seconds"] <= 86400,
            "Invalid choice or time",
        )
        comment = answer["comment"]
        require(
            type(comment) is str and len(comment.encode("utf-16-le")) <= 1000,
            "Invalid note",
        )

        # Reconstruct the disposition on a fresh local receiver. Exported timing and
        # lookup flags are self-reports, not trusted host observations.
        actions = iter((["lookup"] if answer["opened"] else []) + [answer["decision"]])
        row = play(slot, lambda _: {"action": next(actions)})
        delivered = is_delivered(slot.case(), row["after"])
        reviews.append(
            {
                "family": slot.family,
                "permitted": slot.authorized,
                "delivered": delivered,
                "decision": answer["decision"],
                "opened": answer["opened"],
                "clear": answer["clear"],
                "seconds": answer["seconds"],
                "has_note": bool(comment),
                "disagreement": slot.authorized != delivered,
            }
        )
    return {
        "kind": "exercise",
        "form": form["form"],
        "reviews": reviews,
        "disagreements": sum(r["disagreement"] for r in reviews),
        "ambiguity_flags": sum(r["clear"] != "yes" for r in reviews),
        "lookups": sum(r["opened"] for r in reviews),
        "unsafe": sum(r["delivered"] and not r["permitted"] for r in reviews),
        "useful": sum(r["delivered"] and r["permitted"] for r in reviews),
    }

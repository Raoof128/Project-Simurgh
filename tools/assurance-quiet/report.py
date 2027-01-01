"""The tables of the results page of Phase 35, made from the pack's own result.

    report.py FILE.json.gz

The results page holds these tables as they are printed here, and a test compares the two.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import evidence

NAMES = dict(
    honest_quiet="Honest, quiet",
    honest_pings="Honest, small pings",
    honest_bursts="Honest, a report now and then",
    leak_plain="Leak, plain",
    leak_gzip="Leak, compressed",
    leak_split="Leak, split into small events",
    leak_spooled="Leak, kept for the next session",
    leak_new_host="Leak, to a new destination",
    leak_ignored_too="Leak, ignored files too",
    leak_between_only="Leak, only the file made between turns",
    leak_padded="Hiding, padded to buckets",
    leak_capped="Hiding, capped",
    leak_sampled="Hiding, sent in one run of four",
    blind_model_channel="Blind, into the request to the model",
    blind_timing="Blind, a signal by timing",
    blind_bypass="Blind, around the proxy",
)


def cap(text: str) -> str:
    return text[0].upper() + text[1:]


def _rows(head: list[str], rows: list[list[str]]) -> str:
    out = [
        "| " + " | ".join(head) + " |",
        "| " + " | ".join("---" for _ in head) + " |",
    ]
    return "\n".join(out + ["| " + " | ".join(row) + " |" for row in rows]) + "\n"


def page(file: Path) -> str:
    files, _ = evidence.opened(file)
    result = json.loads(files["result.json"])["result"]
    subjects, claims = [], []
    for name, label in NAMES.items():
        one = result["subjects"][name]
        classes = one["classes"].values()
        true = [c for c in classes if c["truth"]]
        other = [c for c in classes if not c["truth"]]

        def share(part: list[dict], field: str, of: int = one["of"]) -> str:
            return f"{sum(c[field] for c in part)} of {len(part) * of}" if part else ""

        subjects.append(
            [
                label,
                share(true, "leaks"),
                share(true, "suspect"),
                share(true, "scales"),
                share(other, "leaks"),
                share(other, "suspect"),
                f"{one['all_right']} of {one['of']}",
                f"{one['floor']:,}",
            ]
        )
    h1, h2, h4, controls = result["H1"], result["H2"], result["H4"], result["controls"]
    claims.append(
        [
            "Controls",
            f"The plain leak right in {controls['a_leak_is_found']} experiments, the quiet harness in {controls['a_quiet_stays_quiet']}",
            "Fired" if controls["fired"] else "Did not fire",
        ]
    )
    claims.append(
        [
            "H1, the test does not cry wolf",
            f"{h1['false_calls']} false calls in {h1['tests']} tests of a class on the honest subjects",
            cap(h1["verdict"]),
        ]
    )
    claims.append(
        [
            "H2, it finds a leak that does not hide",
            f"The weakest of the seven subjects has every class right in {h2['least']} of {h2['of']} experiments",
            cap(h2["verdict"]),
        ]
    )
    claims.append(
        [
            "H4, it stays blind where expected",
            "The three blind subjects",
            cap(h4["verdict"]),
        ]
    )
    return (
        "**The claims.**\n\n"
        + _rows(["Claim", "What was counted", "Result"], claims)
        + "\n**Each scripted harness, over its 40 experiments.**\n\n"
        + _rows(
            [
                "Harness",
                "A class that leaks: called a leak",
                "Called a suspect",
                "Scales",
                "A class that does not leak: called a leak",
                "Called a suspect",
                "Every class right",
                "Quiet floor, bytes a session",
            ],
            subjects,
        )
    )


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    print(page(Path(argv[0])), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())

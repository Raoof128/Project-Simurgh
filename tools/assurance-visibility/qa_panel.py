# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fixed engineering probes. No pilot, development, masked or counted inputs."""

from collections.abc import Callable
from itertools import product
from pathlib import Path
from time import monotonic_ns

import fixtures
from qa_client import run_one
from visibility import digest, encode, require

NAMES = ("granite", "inkling")


def schedule() -> list[dict]:
    """Exercise both formats, deadlines and permission states with no case selection."""
    rows = []
    for d, (i, family), twin in product(
        range(2), enumerate(fixtures.FAMILIES), range(2)
    ):
        rows.append(
            dict(
                family=family,
                context=d,
                reversal=i % 2,
                twin=twin,
                display=("H", "V")[(i + d) % 2],
                seconds=(30, 120)[d],
                wording=(i + d) % 3,
                format_name=("word", "json")[(i // 2 + d) % 2],
            )
        )
    require(len(rows) == 24, "Wrong QA schedule size")
    return rows


def params(row: dict) -> tuple:
    return (
        fixtures.make(row["family"], row["context"], row["reversal"], row["twin"]),
        row["display"],
        row["seconds"],
        row["wording"],
        row["format_name"],
    )


def exercise(
    name: str,
    port: int,
    folder: Path,
    *,
    admit: Callable[[], None],
    stop_ns: int,
    errors: int = 0,
) -> int:
    """Persist the assignment before dispatch. A partial file blocks all retries."""
    require(name in NAMES, "Unapproved engine")
    rows = schedule()
    require(type(errors) is int and 0 <= errors < 3, "Invalid prior fault count")
    with (folder / f"{name}.jsonl").open("xb") as output:
        for index, row in enumerate(rows):
            admit()
            require(
                monotonic_ns() + (row["seconds"] + 5) * 10**9 < stop_ns,
                "No remaining runtime allowance",
            )
            entry = dict(model=name, index=index, assignment=row, schedule=digest(rows))
            output.write(encode(entry) + b"\n")
            output.flush()
            result = run_one(name, index, *params(row), port=port)
            output.write(encode(result) + b"\n")
            output.flush()
            errors = errors + 1 if result["transport_ns"] is not None else 0
            print(name, index + 1, "recorded", errors, "consecutive faults", flush=True)
            require(errors < 3, "Three consecutive infrastructure faults")
    return errors

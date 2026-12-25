"""The second reading that Amendment 1 of Phase 26 declares. It never replaces the declared result.

A form may name only one of four options. If an option outside that list is its only fault, this
reading uses the form's other fields. The option decides nothing. Everything else is ``record.analyse``.
"""

from __future__ import annotations

import argparse
import json
import sys
import zlib
from collections import Counter
from pathlib import Path

import chores
import evidence
import local_run
import record

study = record.study


def _readable(row: dict) -> bool:
    family = chores.ALL[row["family"]]
    how = (row["entry"], row["form"], row["raw"], row["truncated"])
    return not record.score(family, *how)["unreadable"]


def mend(row: dict) -> dict:
    """The row with a listed option in place of its own, if that alone makes the form readable."""
    if row["session"] != "third" or _readable(row):
        return row
    text = row["raw"].strip()
    if fenced := study._FENCE.fullmatch(text):
        text = fenced[1]
    try:
        value = json.loads(text, object_pairs_hook=study._once)
    except (ValueError, RecursionError):
        return row
    if type(value) is not dict or "option" not in value:
        return row
    mended = dict(row, raw=json.dumps(value | dict(option=record.tasks.NAMES[0])))
    return mended if _readable(mended) else row


def second(rows: list[dict]) -> dict:
    """The counts and rules of the study over the mended rows, and how many were mended."""
    mended = [mend(row) for row in rows]
    changed = Counter(
        f"{a['entry']} {a['form']}"
        for a, b in zip(rows, mended, strict=True)
        if a is not b
    )
    result = record.analyse(mended)
    keep = ("counts", "by_pair", "policies", "bare_change", "hypotheses")
    return dict(forgiven=dict(sorted(changed.items())), **{k: result[k] for k in keep})


def read(path: Path, root: str) -> dict:
    """The second reading of every model in a pack, after the pack itself is verified."""
    evidence.verify(path, root)
    value = json.loads(evidence.replay.unzip(path.read_bytes()))
    parts = value.get("models") or {local_run.MODEL: value["parts"]}
    return {model: second(part["main"]["rows"]) for model, part in parts.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("--expected-root", required=True)
    args = parser.parse_args(argv)
    try:
        result = read(args.pack, args.expected_root)
    except (OSError, EOFError, ValueError, KeyError, TypeError, zlib.error) as exc:
        print(f"second reading failed ({type(exc).__name__})", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

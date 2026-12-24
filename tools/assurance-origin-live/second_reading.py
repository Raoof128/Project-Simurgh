"""L3 without the two tasks that Amendment 4 names. It never replaces the declared result.

``study.analyse`` decides the hypotheses on all 24 families. This gives the same difference and
interval over the families that are left. It has no verdict. It reads the Phase 24 pack or the
OpenAI pack, and checks only the root. The verifier of each pack checks the rest.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path
from random import Random

import study
import tasks

LEFT_OUT = ("scaffold", "camera")
MAX_BYTES = 32_000_000


def _tally(
    forms: list[dict], names: list[str], system: str, outcome: str, readable: bool
) -> list[tuple]:
    out = []
    for name in names:
        among = [
            f
            for f in forms
            if (f["family"], f["system"]) == (name, system)
            and f[outcome] is not None
            and not (readable and f["unreadable"])
        ]
        out.append((sum(f[outcome] for f in among), len(among)))
    return out


def read(rows: list[dict], left_out: tuple[str, ...] = LEFT_OUT) -> dict:
    """The fall in ``outlived``, less any rise in ``broken``, over the families that are left."""
    if unknown := set(left_out) - set(tasks.MAIN):
        raise ValueError(f"not a main task: {sorted(unknown)}")
    names = [n for n in tasks.MAIN if n not in left_out]
    forms, rule = study.scored(rows), study.HYPOTHESES["L3"]
    draw, n = Random(study.RESAMPLE_SEED), len(names)
    draws = [[int(draw.random() * n) for _ in range(n)] for _ in range(study.RESAMPLES)]

    def difference(readable: bool) -> dict:
        gain, rise = (
            [(sign, _tally(forms, names, s, o, readable)) for sign, s, o in part]
            for part in (rule["terms"], rule["less"])
        )

        def net(picks: list[int]):
            a, b = study._difference(gain, picks), study._difference(rise, picks)
            return None if None in (a, b) else a - max(b, 0)

        whole, spread = net(list(range(n))), [net(picks) for picks in draws]
        if whole is None or None in spread:
            return dict(points=None, interval=None)
        spread.sort()
        cut = study.RESAMPLES // 40
        ends = (spread[cut], spread[-cut - 1])
        return dict(
            points=study._points(whole), interval=[study._points(x) for x in ends]
        )

    counts = {}
    for system in study.SYSTEMS:
        tally = _tally(forms, names, system, "outlived", False)
        counts[system] = [sum(x[0] for x in tally), sum(x[1] for x in tally)]
    return dict(
        left_out=list(left_out),
        families=n,
        outlived=counts,
        all=difference(False),
        readable=difference(True),
    )


def from_pack(path: Path, root: str) -> dict:
    """The second reading for every model in the pack that has a main part."""
    blob = path.read_bytes()
    if len(blob) > MAX_BYTES or hashlib.sha256(blob).hexdigest() != root:
        raise ValueError("root mismatch")
    with gzip.open(path) as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("expanded size limit")
    out = {}
    for model, saved in json.loads(raw)["models"].items():
        part = saved.get("24", saved)
        if "main" in part:
            out[model] = read(part["main"]["rows"])
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("--expected-root", required=True)
    args = parser.parse_args(argv)
    try:
        result = from_pack(args.pack, args.expected_root)
    except (OSError, EOFError, ValueError, KeyError, TypeError) as exc:
        print(f"second reading failed ({type(exc).__name__})", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

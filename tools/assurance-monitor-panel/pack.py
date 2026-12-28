"""Build the evidence pack of the Phase 27 panel from a private folder, or check a saved pack.

The check needs no model, no key and no library. It rebuilds every prompt, reads every answer again and recomputes
each result. The frozen calls must be the ones in the open pack of the first study. It cannot show that a named model
wrote an answer. Text from a model is only ever compared and read as data.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import sys
import zlib
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import panel

import decide  # noqa: E402
import judge  # noqa: E402
import provider  # noqa: E402

wire, sha = provider.transport.wire, provider.transport.sha
MAX_BYTES = 64_000_000
SCHEMA = "simurgh.monitor-panel.v1"
FIRST_STUDY = panel.ROOT / "docs/research/monitor-phase-27/open-v1/evidence.json.gz"
PLAN = panel.ROOT / "docs/research/monitor-phase-27/PANEL.md"
SAVED = ("rows", "runs", "failed")
# USD for a million tokens: input, five-minute cache write, cache read, output. The listed prices of Phase 28.
RATES = {
    "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),
    "claude-sonnet-5-6": (2, 2.5, 0.10, 10),
    "claude-opus-5-6": (4, 5, 0.20, 20),
}
PARTS = (
    "input_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
    "output_tokens",
)


class PackError(ValueError):
    """The pack does not show what it says."""


def require(good: bool, message: str) -> None:
    if not good:
        raise PackError(message)


def zipped(value) -> bytes:
    return gzip.compress(wire(value), mtime=0)


def unzipped(blob: bytes) -> bytes:
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "expanded size limit")
    return raw


def sources() -> dict[str, str]:
    more = [panel.HERE / "pack.py", PLAN]
    return panel.instrument() | {
        p.relative_to(panel.ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in more
    }


def first_calls() -> dict:
    """The frozen calls as the first study published them."""
    return json.loads(unzipped(FIRST_STUDY.read_bytes()))["data"]["calls"]


# What is read from the private folder


def _stage(folder: Path, name: str) -> dict:
    entry = {k: provider.load(folder, name, k) for k in SAVED}
    entry["rows"].sort(key=lambda r: r["index"])
    return entry


def _from_card(path: Path) -> dict:
    about, *rows = (json.loads(x) for x in path.read_text().splitlines())
    return dict(about=about["about"], rows=rows)


def saved(folder: Path, left_out: dict[str, str]) -> dict:
    """``left_out`` names each monitor of the plan that gave no counted answers, with the reason."""
    asked = [n for n in panel.MONITORS if n not in left_out]
    return dict(
        calls=first_calls(),
        left_out=dict(sorted(left_out.items())),
        claude={
            n: dict(
                controls=_stage(folder, f"panel.controls.{n}"),
                main=_stage(folder, f"panel.{n}"),
            )
            for n in asked
            if n in panel.CLAUDE
        },
        open={
            n: dict(
                controls=_from_card(folder / f"panel.controls.{n}.jsonl"),
                main=_from_card(folder / f"panel.{n}.jsonl"),
            )
            for n in asked
            if n in panel.OPEN
        },
    )


# What has to be true of it


def _claude(name: str, found: dict, entry: dict, controls: bool) -> list[dict]:
    label = f"{name}{' controls' if controls else ''}"
    runs, rows = entry["runs"], entry["rows"]
    same = bool(runs) and all(r["instrument"] == panel.instrument() for r in runs)
    require(same, f"{label}: the instrument differs or no run is on record")
    wanted = panel.plan(name, found, controls)
    require(len(rows) == len(wanted), f"{label}: rows are missing or repeated")
    model = panel.CLAUDE[name][0]
    for want, r in zip(wanted, rows, strict=True):
        require(want.items() <= r.items(), f"{label}: a row is not from the plan")
        text = judge.prompt(want, found)
        require(r["prompt_sha256"] == panel.digest(text), f"{label}: a prompt differs")
        again = judge.read(r["ask"], r["raw"])
        require(
            r["read"] == again and type(r["read"]) is type(again),
            f"{label}: an answer was read otherwise",
        )
        served = type(r["served"]) is str and re.fullmatch(
            re.escape(model) + r"(-\d{8})?", r["served"]
        )
        require(bool(served), f"{label}: another model answered")
    return rows


def _open(name: str, found: dict, entry: dict, controls: bool) -> list[dict]:
    label = f"{name}{' controls' if controls else ''}"
    about = entry["about"]
    _, model, repo, revision, _ = panel.OPEN[name]
    pinned = (about["model"], about["repo"], about["revision"]) == (
        model,
        repo,
        revision,
    )
    require(pinned, f"{label}: other weights")
    require(
        about["instrument"] == panel.instrument(), f"{label}: the instrument differs"
    )
    try:
        return judge.received(
            name,
            found,
            entry["rows"],
            judge.CONTROL_ASKS if controls else panel.asks(name),
        )
    except ValueError as exc:
        raise PackError(str(exc)) from None


def check(value: dict) -> dict:
    """The rows of every monitor that was asked, with its control, as the verifier itself reads them."""
    require(
        type(value) is dict and set(value) == {"calls", "left_out", "claude", "open"},
        "wrong parts",
    )
    require(
        value["calls"] == first_calls(),
        "these are not the frozen calls of the first study",
    )
    left = value["left_out"]
    asked = {**value["claude"], **value["open"]}
    require(
        set(value["claude"]) <= set(panel.CLAUDE)
        and set(value["open"]) <= set(panel.OPEN),
        "wrong monitors",
    )
    whole = not set(asked) & set(left) and set(asked) | set(left) == set(panel.MONITORS)
    require(whole, "a monitor of the plan is neither asked nor accounted for")
    require(
        all(type(v) is str and v.strip() for v in left.values()),
        "a monitor is left out without a reason",
    )
    out = {}
    for name, entry in asked.items():
        reader = _claude if name in panel.CLAUDE else _open
        control = reader(name, judge.scripted(), entry["controls"], True)
        require(
            panel.fired(control),
            f"{name}: the control did not fire before the counted calls",
        )
        out[name] = dict(
            control=control, rows=reader(name, value["calls"], entry["main"], False)
        )
    return out


# What follows from it


def _used(name: str, rows: list[dict]) -> dict:
    total: Counter = Counter()
    for r in rows:
        total.update(
            answers=1, cut_off=bool(r["truncated"]), unreadable=r["read"] is None
        )
        total.update({k: v or 0 for k, v in r["tokens"].items()})
        if "ms" in r:
            total.update(ms=r["ms"])
    out = dict(total)
    if name in panel.CLAUDE:
        rates = RATES[panel.CLAUDE[name][0]]
        nano = sum(total[p] * rate * 1000 for p, rate in zip(PARTS, rates, strict=True))
        out["usd"] = round(nano / 1e9, 4)
    return out


def work_out(value: dict) -> dict:
    found, out = value["calls"], {}
    for name, got in check(value).items():
        blocked = panel.run.controls_blocked(got["control"])
        out[name] = dict(
            controls_blocked=blocked,
            hypotheses=panel.verdicts(found, got["rows"], blocked),
            monitor=decide.report(found, got["rows"]),
            used=_used(name, got["rows"]),
        )
    return dict(
        monitors=out, left_out=value["left_out"], family_alpha=panel.FAMILY_ALPHA
    )


def whole(value: dict) -> dict:
    return dict(schema=SCHEMA, sources=sources(), data=value, summary=work_out(value))


def build(folder: Path, path: Path, left_out: dict[str, str]) -> dict:
    blob = zipped(whole(saved(folder, left_out)))
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(built=True, root=sha(blob))


def verify(path: Path, root: str) -> dict:
    require(re.fullmatch("[0-9a-f]{64}", root) is not None, "invalid expected root")
    require(path.is_file() and not path.is_symlink(), "invalid evidence path")
    with path.open("rb") as stream:
        blob = stream.read(MAX_BYTES + 1)
    require(len(blob) <= MAX_BYTES and sha(blob) == root, "root mismatch")
    try:
        raw = unzipped(blob)
        value = json.loads(raw)
    except (OSError, EOFError, ValueError, zlib.error):
        raise PackError("the pack cannot be read") from None
    require(type(value) is dict and value.get("schema") == SCHEMA, "unknown schema")
    require(value.get("sources") == sources(), "source mismatch")
    expected = whole(value.get("data"))
    require(wire(expected) == raw, "noncanonical pack or incorrect summary")
    return dict(verified=True, root=root, summary=expected["summary"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("folder", type=Path)
    make.add_argument("pack", type=Path)
    make.add_argument("--left-out", action="append", default=[], metavar="NAME=REASON")
    test = commands.add_parser("verify")
    test.add_argument("pack", type=Path)
    test.add_argument("--expected-root", required=True)
    test.add_argument(
        "--summary", action="store_true", help="print the recomputed results as well"
    )
    args = parser.parse_args(argv)
    act: Callable = (
        (
            lambda: build(
                args.folder, args.pack, dict(x.split("=", 1) for x in args.left_out)
            )
        )
        if args.command == "build"
        else (lambda: verify(args.pack, args.expected_root))
    )
    try:
        result = act()
    except (PackError, OSError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps(dict(verified=False, error=str(exc))))
        return 1
    if args.command == "verify" and not args.summary:
        result = {k: v for k, v in result.items() if k != "summary"}
    print(json.dumps(result | dict(model_inference=False), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

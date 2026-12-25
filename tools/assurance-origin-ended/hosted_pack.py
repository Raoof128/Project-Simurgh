"""Build the evidence pack of the OpenAI part of Phase 25, or check a saved pack without a key.

The check rebuilds every prompt, reads every form again and recomputes each result. It cannot show that
a named model wrote an answer.
"""

from __future__ import annotations

import argparse
import re
import sys
import zlib
from pathlib import Path

import ended
import families
import hosted
import pack

contracts, replay = pack.contracts, pack.replay
PackError, require = pack.PackError, pack.require
SCHEMA = "simurgh.origin-ended-openai.v1"
KINDS = ("rows", "runs", "failed")


def sources() -> dict[str, str]:
    others = (
        pack.PROTOCOL,
        families.HERE / "pack.py",
        families.HERE / "hosted_pack.py",
        families.HERE / "collect.py",
        families.EARLIER / "replay.py",
        replay.PRIOR / "contracts.py",
    )
    return hosted.instrument() | {
        p.relative_to(hosted.ROOT).as_posix(): contracts.sha(p.read_bytes())
        for p in others
    }


def rows_of(model: str, part: str, entry: dict) -> list[dict]:
    label = f"{model} {part}"
    require(bool(entry["runs"]), f"{label}: no record of a run")
    for run in entry["runs"]:
        same = run["instrument"] == hosted.instrument()
        require(same, f"{label}: instrument differs")
    rows = entry["rows"]
    require(len(rows) == len(ended.schedule(part)), f"{label}: missing rows")
    try:
        ended.check(part, rows)
    except ValueError as exc:
        raise PackError(f"{label}: {exc}") from None
    served = all(hosted.live.served_by(model, r["served"]) for r in rows)
    require(served, f"{label}: another model answered")
    return rows


def evidence(models: dict) -> dict:
    """The whole pack, worked out again from the saved answers."""
    require(set(models) == set(hosted.MODELS), "wrong models")
    checked = {}
    for model in hosted.MODELS:
        parts = models[model]
        require(set(parts) == set(ended.PARTS), f"{model}: wrong parts")
        checked[model] = {p: rows_of(model, p, parts[p]) for p in ended.PARTS}
    summary, used = {}, {}
    for model, rows in checked.items():
        parts = models[model]
        summary[model] = ended.analyse(rows["main"])
        every = [r["tokens"] for group in rows.values() for r in group]
        used[model] = dict(
            answers=len(every),
            failed_attempts=sum(len(parts[p]["failed"]) for p in ended.PARTS),
            **{
                k: sum(t[k] or 0 for t in every)
                for k in ("input", "output", "reasoning")
            },
        )
    verdict = summary[hosted.PRIMARY]["hypotheses"]["E3"]["verdict"]
    return dict(
        schema=SCHEMA,
        sources=sources(),
        models=models,
        summary=summary,
        used=used,
        primary=dict(model=hosted.PRIMARY, E3=verdict),
    )


def build(folder: Path, path: Path) -> dict:
    models: dict = {}
    for model in hosted.MODELS:
        models[model] = {}
        for part in ended.PARTS:
            entry = {
                k: hosted.live.load(folder, k, model, hosted.PHASE, part) for k in KINDS
            }
            entry["rows"].sort(key=lambda r: r["index"])
            if entry["rows"]:
                models[model][part] = entry
    blob = replay.zipped(evidence(models))
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(built=True, root=contracts.sha(blob))


def verify(path: Path, root: str) -> dict:
    require(re.fullmatch("[0-9a-f]{64}", root) is not None, "invalid expected root")
    require(path.is_file() and not path.is_symlink(), "invalid evidence path")
    with path.open("rb") as stream:
        blob = stream.read(replay.MAX_BYTES + 1)
    good = len(blob) <= replay.MAX_BYTES and contracts.sha(blob) == root
    require(good, "root mismatch")
    raw = replay.unzip(blob)
    value = contracts.decode(raw)
    good = type(value) is dict and value.get("sources") == sources()
    require(good, "source mismatch")
    expected = evidence(value["models"])
    require(contracts.wire(expected) == raw, "noncanonical pack or incorrect summary")
    keys = ("summary", "used", "primary")
    return dict(verified=True, root=root, **{k: expected[k] for k in keys})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("folder", type=Path)
    make.add_argument("pack", type=Path)
    check = commands.add_parser("verify")
    check.add_argument("pack", type=Path)
    check.add_argument("--expected-root", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            result = build(args.folder, args.pack)
        else:
            result = verify(args.pack, args.expected_root)
    except (OSError, EOFError, ValueError, KeyError, TypeError, zlib.error) as exc:
        detail = str(exc) if isinstance(exc, PackError) else type(exc).__name__
        print(f"Phase 25 OpenAI {args.command} failed ({detail})", file=sys.stderr)
        return 1
    print(contracts.wire(dict(result, model_inference=False)).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

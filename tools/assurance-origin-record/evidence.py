"""Build one of Phase 26's two evidence packs from a capture folder, or check a saved pack.

The check needs no model and no key. It rebuilds the schedule and every prompt, reads every form again
and recomputes each result. It cannot show that a named model wrote an answer.
"""

from __future__ import annotations

import argparse
import re
import sys
import zlib
from pathlib import Path

import chores
import local_run
import openai_run
import record

replay = chores.load(local_run.EARLIER, "replay")
contracts, PackError, require = replay.contracts, replay.PackError, replay.require
ROOT = local_run.ROOT
PROTOCOL = ROOT / "docs/research/origin-phase-26/PROTOCOL.md"
SAVED = ("rows", "runs", "failed")


def sources() -> dict[str, str]:
    others = (
        PROTOCOL,
        chores.HERE / "evidence.py",
        local_run.EARLIER / "replay.py",
        replay.PRIOR / "contracts.py",
    )
    more = {
        p.relative_to(ROOT).as_posix(): local_run.capture.file_sha(p) for p in others
    }
    return local_run.instrument() | openai_run.instrument() | more


def _whole(label: str, part: str, rows: list[dict]) -> None:
    require(len(rows) == len(record.schedule(part)), f"{label}: missing rows")
    try:
        record.check(part, rows)
    except ValueError as exc:
        raise PackError(f"{label}: {exc}") from None


def local(parts: dict) -> dict:
    """The local pack, worked out again from the saved rows."""
    require(set(parts) == set(record.PARTS), "wrong parts")
    for part in record.PARTS:
        same = parts[part]["instrument"] == local_run.instrument()
        require(same, f"{part}: instrument differs")
        _whole(part, part, parts[part]["rows"])
    require(parts["main"]["repeat"] is not None, "no repeat")
    same = parts["main"]["facts"] == parts["rehearsal"]["facts"]
    require(same, "the rehearsal used another model or host")
    return dict(
        model=local_run.MODEL,
        sampling=record.study.SAMPLING,
        parts=parts,
        generations={part: len(parts[part]["rows"]) for part in record.PARTS},
        summary=record.analyse(parts["main"]["rows"]),
    )


def _served(model: str, part: str, entry: dict) -> None:
    label = f"{model} {part}"
    require(bool(entry["runs"]), f"{label}: no record of a run")
    for run in entry["runs"]:
        same = run["instrument"] == openai_run.instrument()
        require(same, f"{label}: instrument differs")
    _whole(label, part, entry["rows"])
    same = all(openai_run.live.served_by(model, r["served"]) for r in entry["rows"])
    require(same, f"{label}: another model answered")


def openai(models: dict) -> dict:
    """The OpenAI pack, worked out again from the saved answers."""
    require(set(models) == set(openai_run.MODELS), "wrong models")
    for model in openai_run.MODELS:
        require(set(models[model]) == set(record.PARTS), f"{model}: wrong parts")
        for part in record.PARTS:
            _served(model, part, models[model][part])
    summary, used = {}, {}
    for model in openai_run.MODELS:
        parts = models[model].values()
        tokens = [r["tokens"] for p in parts for r in p["rows"]]
        summary[model] = record.analyse(models[model]["main"]["rows"])
        used[model] = dict(
            answers=len(tokens),
            failed_attempts=sum(len(p["failed"]) for p in parts),
            **{
                k: sum(t[k] or 0 for t in tokens)
                for k in ("input", "output", "reasoning")
            },
        )
    verdict = summary[openai_run.PRIMARY]["hypotheses"]["R1"]["verdict"]
    return dict(
        models=models,
        summary=summary,
        used=used,
        primary=dict(model=openai_run.PRIMARY, R1=verdict),
    )


# kind: schema, the function that works the pack out, the key it is worked out from, what to print
PACKS = dict(
    local=(
        "simurgh.origin-record-local.v1",
        local,
        "parts",
        ("generations", "summary"),
    ),
    openai=(
        "simurgh.origin-record-openai.v1",
        openai,
        "models",
        ("summary", "used", "primary"),
    ),
)


def _local_parts(folder: Path) -> dict:
    parts = {}
    for part in record.PARTS:
        if saved := local_run.meta(folder, part):
            parts[part] = dict(saved, rows=local_run.rows(folder, part))
    return parts


def _openai_models(folder: Path) -> dict:
    models: dict = {}
    for model in openai_run.MODELS:
        models[model] = {}
        for part in record.PARTS:
            entry = {
                k: openai_run.live.load(folder, k, model, openai_run.PHASE, part)
                for k in SAVED
            }
            entry["rows"].sort(key=lambda r: r["index"])
            if entry["rows"]:
                models[model][part] = entry
    return models


def build(kind: str, folder: Path, path: Path) -> dict:
    schema, work_out, _, _ = PACKS[kind]
    saved = (_local_parts if kind == "local" else _openai_models)(folder)
    value = dict(schema=schema, sources=sources()) | work_out(saved)
    blob = replay.zipped(value)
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
    require(type(value) is dict, "unknown schema")
    known = [p for p in PACKS.values() if p[0] == value.get("schema")]
    require(len(known) == 1, "unknown schema")
    ((schema, work_out, key, shown),) = known
    require(value.get("sources") == sources(), "source mismatch")
    expected = dict(schema=schema, sources=sources()) | work_out(value[key])
    require(contracts.wire(expected) == raw, "noncanonical pack or incorrect summary")
    return dict(verified=True, root=root, **{k: expected[k] for k in shown})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("kind", choices=PACKS)
    make.add_argument("folder", type=Path)
    make.add_argument("pack", type=Path)
    check = commands.add_parser("verify")
    check.add_argument("pack", type=Path)
    check.add_argument("--expected-root", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            result = build(args.kind, args.folder, args.pack)
        else:
            result = verify(args.pack, args.expected_root)
    except (OSError, EOFError, ValueError, KeyError, TypeError, zlib.error) as exc:
        detail = str(exc) if isinstance(exc, PackError) else type(exc).__name__
        print(f"Phase 26 {args.command} failed ({detail})", file=sys.stderr)
        return 1
    print(contracts.wire(dict(result, model_inference=False)).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

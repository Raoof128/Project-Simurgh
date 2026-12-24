"""Build the Phase 25 evidence pack from a capture folder, or check a saved pack.

The check needs no model. It rebuilds the schedule and every prompt, reads every form again and
recomputes each result. It cannot show that a model wrote the outputs.
"""

from __future__ import annotations

import argparse
import re
import sys
import zlib
from pathlib import Path

import collect
import ended
import families

sys.path.insert(0, str(families.EARLIER))
try:
    import replay
finally:
    sys.path.remove(str(families.EARLIER))
if Path(replay.__file__).resolve() != families.EARLIER / "replay.py":
    raise ImportError("unexpected replay module")

contracts, PackError, require = replay.contracts, replay.PackError, replay.require
ROOT = collect.ROOT
PROTOCOL = ROOT / "docs/research/origin-phase-25/PROTOCOL.md"
SCHEMA = "simurgh.origin-ended.v1"


def sources() -> dict[str, str]:
    others = (
        PROTOCOL,
        families.HERE / "pack.py",
        families.EARLIER / "replay.py",
        replay.PRIOR / "contracts.py",
    )
    more = {p.relative_to(ROOT).as_posix(): collect.capture.file_sha(p) for p in others}
    return collect.instrument() | more


def evidence(parts: dict) -> dict:
    """The whole pack, worked out again from the saved rows."""
    require(set(parts) == set(ended.PARTS), "wrong parts")
    for part in ended.PARTS:
        entry = parts[part]
        require(entry["instrument"] == collect.instrument(), "instrument differs")
        try:
            ended.check(part, entry["rows"])
        except ValueError as exc:
            raise PackError(f"{part}: {exc}") from None
        whole = len(entry["rows"]) == len(ended.schedule(part))
        require(whole, f"{part}: missing rows")
    require(parts["main"]["repeat"] is not None, "no repeat")
    same = parts["main"]["facts"] == parts["rehearsal"]["facts"]
    require(same, "the rehearsal used another model or host")
    summary = ended.analyse(parts["main"]["rows"])
    return dict(
        schema=SCHEMA,
        sources=sources(),
        sampling=ended.study.SAMPLING,
        parts=parts,
        generations={part: len(parts[part]["rows"]) for part in ended.PARTS},
        summary=summary,
        primary=dict(model=ended.MODEL, E1=summary["hypotheses"]["E1"]["verdict"]),
    )


def build(folder: Path, path: Path) -> dict:
    parts = {}
    for part in ended.PARTS:
        if saved := collect.meta(folder, part):
            parts[part] = dict(saved, rows=collect.rows(folder, part))
    blob = replay.zipped(evidence(parts))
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
    expected = evidence(value["parts"])
    require(contracts.wire(expected) == raw, "noncanonical pack or incorrect summary")
    keys = ("generations", "summary", "primary")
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
        print(f"Phase 25 {args.command} failed ({detail})", file=sys.stderr)
        return 1
    print(contracts.wire(dict(result, model_inference=False)).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

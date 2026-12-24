"""Build the Phase 24 evidence pack from a capture folder, or check a saved pack.

The check needs no model. It rebuilds the schedule and every prompt, reads every form again and
recomputes each result. It cannot show that a model wrote the outputs.
"""

from __future__ import annotations

import argparse
import gzip
import io
import re
import sys
import zlib
from pathlib import Path

import capture
import study

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = ROOT / "tools/assurance-continuity"
DOCS = ROOT / "docs/research/origin-phase-24"
SCHEMA = "simurgh.origin-live.v1"
MAX_BYTES = 32_000_000

sys.path.insert(0, str(PRIOR))
try:
    import contracts
finally:
    sys.path.remove(str(PRIOR))
if Path(contracts.__file__).resolve() != PRIOR / "contracts.py":
    raise ImportError("unexpected contracts module")


class PackError(ValueError):
    """A failed check whose text is safe to print."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise PackError(message)


def sources() -> dict[str, str]:
    names = ("tasks.py", "study.py", "capture.py", "replay.py")
    paths = [DOCS / "PROTOCOL.md", PRIOR / "contracts.py", *(HERE / n for n in names)]
    return {p.relative_to(ROOT).as_posix(): capture.file_sha(p) for p in paths}


def zipped(value: dict) -> bytes:
    return gzip.compress(contracts.wire(value), mtime=0)


def unzip(blob: bytes) -> bytes:
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "expanded size limit")
    return raw


def rows_of(model: str, parts: dict, part: str) -> list[dict]:
    entry = parts[part]
    require(entry["instrument"] == capture.instrument(), f"{model} instrument differs")
    rows = entry["rows"]
    try:
        study.check(part, rows)
    except ValueError as exc:
        raise PackError(f"{model} {part}: {exc}") from None
    require(len(rows) == len(study.schedule(part)), f"{model} {part}: missing rows")
    return rows


def evidence(models: dict) -> dict:
    """The whole pack, worked out again from the saved rows."""
    require(set(models) == set(study.MODELS), "wrong models")
    summary, generations = {}, dict.fromkeys(study.PARTS, 0)
    for model in study.MODELS:
        parts = models[model]
        for part in ("rehearsal", "qualification"):
            require(part in parts, f"{model} has no {part}")
            generations[part] += len(rows_of(model, parts, part))
        repeat = parts["qualification"]["repeat"]
        require(repeat is not None, f"{model} has no repeat")
        eligibility = study.eligibility(parts["qualification"]["rows"])
        require(
            eligibility["eligible"] == ("main" in parts),
            f"{model} main rows do not follow from its qualification",
        )
        analysis = None
        if "main" in parts:
            rows = rows_of(model, parts, "main")
            generations["main"] += len(rows)
            analysis = study.analyse(rows)
        summary[model] = dict(eligibility=eligibility, repeat=repeat, analysis=analysis)
    first = summary[study.PRIMARY]["analysis"]
    verdict = first["hypotheses"]["L3"]["verdict"] if first else "undecided"
    return dict(
        schema=SCHEMA,
        sources=sources(),
        sampling=study.SAMPLING,
        models=models,
        generations=generations,
        summary=summary,
        primary=dict(model=study.PRIMARY, L3=verdict),
    )


def build(folder: Path, path: Path) -> dict:
    models: dict = {}
    for model in study.MODELS:
        models[model] = {}
        for part in study.PARTS:
            if meta := capture.load_meta(folder, model, part):
                rows = capture.load_rows(folder, model, part)
                models[model][part] = dict(meta, rows=rows)
    blob = zipped(evidence(models))
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(built=True, root=contracts.sha(blob))


def verify(path: Path, root: str) -> dict:
    require(re.fullmatch("[0-9a-f]{64}", root) is not None, "invalid expected root")
    require(path.is_file() and not path.is_symlink(), "invalid evidence path")
    with path.open("rb") as stream:
        blob = stream.read(MAX_BYTES + 1)
    require(len(blob) <= MAX_BYTES and contracts.sha(blob) == root, "root mismatch")
    raw = unzip(blob)
    pack = contracts.decode(raw)
    require(type(pack) is dict and pack.get("sources") == sources(), "source mismatch")
    expected = evidence(pack["models"])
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
        print(f"Phase 24 {args.command} failed ({detail})", file=sys.stderr)
        return 1
    print(contracts.wire(dict(result, model_inference=False)).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

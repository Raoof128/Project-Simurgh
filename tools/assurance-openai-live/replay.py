"""Build the evidence pack for the live OpenAI parts, or check a saved pack without a key.

The check rebuilds every message, reads every answer again and recomputes each count. With
``--replay`` it also runs the part 23 labs again. It cannot show that a named model wrote an answer.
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
import parts

contracts = parts.contracts
ROOT = parts.TOOLS.parent
DOCS = ROOT / "docs/research/openai-live-22-24"
SCHEMA = "simurgh.openai-live.v1"
MAX_BYTES = 32_000_000


class PackError(ValueError):
    """A failed check whose text is safe to print."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise PackError(message)


def sources() -> dict[str, str]:
    names = [
        "docs/research/openai-live-22-24/PROTOCOL.md",
        "tools/assurance-openai-live/replay.py",
        "tools/assurance-continuity/contracts.py",
    ]
    return capture.instrument() | {
        n: contracts.sha((ROOT / n).read_bytes()) for n in names
    }


def zipped(value: dict) -> bytes:
    return gzip.compress(contracts.wire(value), mtime=0)


def unzip(blob: bytes) -> bytes:
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "expanded size limit")
    return raw


def rows_of(model: str, saved: dict, part: str, stage: str) -> list[dict]:
    label = f"{model} {part} {stage}"
    require(stage in saved.get(part, {}), f"{label} is missing")
    entry = saved[part][stage]
    for run in entry["runs"]:
        require(
            run["instrument"] == capture.instrument(), f"{label}: instrument differs"
        )
    rows = entry["rows"]
    try:
        parts.check(part, stage, rows)
    except (ValueError, KeyError, TypeError, IndexError):
        raise PackError(f"{label}: rows do not follow the protocol") from None
    require(
        all(capture.served_by(model, r["served"]) for r in rows),
        f"{label}: another model answered",
    )
    return rows


def evidence(models: dict, labs: dict) -> dict:
    """The whole pack, worked out again from the saved answers and labs."""
    require(set(models) == set(parts.MODELS), "wrong models")
    summary, used, routes = {}, {}, set()
    for model in parts.MODELS:
        saved = models[model]
        rows = {
            (part, stage): rows_of(model, saved, part, stage)
            for part in parts.PARTS
            for stage in parts.STAGES[part]
            if (part, stage) != ("24", "main")
        }
        eligibility = parts.P24.eligibility(parts.rows24(rows["24", "qualification"]))
        require(
            eligibility["eligible"] == ("main" in saved["24"]),
            f"{model}: main rows do not follow from its qualification",
        )
        analysis = None
        if eligibility["eligible"]:
            rows["24", "main"] = rows_of(model, saved, "24", "main")
            analysis = parts.P24.analyse(parts.rows24(rows["24", "main"]))
        routes |= {r for x in rows["23", "main"] if (r := parts.read23(x))}
        try:
            live23 = parts.analyse23(rows["23", "main"], labs)
        except KeyError:
            raise PackError("a lab is missing") from None
        summary[model] = {
            "22": parts.analyse22(rows["22", "main"]),
            "23": live23,
            "24": dict(eligibility=eligibility, analysis=analysis),
        }
        every = [r["tokens"] for group in rows.values() for r in group]
        used[model] = dict(
            answers=len(every),
            failed_attempts=sum(
                len(stage["failed"])
                for part in saved.values()
                for stage in part.values()
            ),
            **{
                k: sum(t[k] or 0 for t in every)
                for k in ("input", "output", "reasoning")
            },
        )
    require(set(labs) == {"/".join(r) for r in routes}, "labs do not match the choices")
    first = summary[parts.PRIMARY]["24"]["analysis"]
    verdict = first["hypotheses"]["L3"]["verdict"] if first else "undecided"
    return dict(
        schema=SCHEMA,
        sources=sources(),
        models=models,
        labs=labs,
        summary=summary,
        used=used,
        primary=dict(model=parts.PRIMARY, L3=verdict),
    )


def gather(folder: Path) -> dict:
    models: dict = {}
    for model in parts.MODELS:
        models[model] = {part: {} for part in parts.PARTS}
        for part in parts.PARTS:
            for stage in parts.STAGES[part]:
                kinds = {
                    k: capture.load(folder, k, model, part, stage)
                    for k in ("rows", "runs", "failed")
                }
                if kinds["rows"]:
                    kinds["rows"].sort(key=lambda r: r["index"])
                    models[model][part][stage] = kinds
    return models


def choices(models: dict) -> list[tuple]:
    rows = [r for m in models.values() for r in m["23"]["main"]["rows"]]
    return [r for x in rows if (r := parts.read23(x))]


def build(folder: Path, path: Path) -> dict:
    models = gather(folder)
    blob = zipped(evidence(models, parts.run_labs(choices(models))))
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(built=True, root=contracts.sha(blob))


def verify(path: Path, root: str, labs: bool = False) -> dict:
    require(re.fullmatch("[0-9a-f]{64}", root) is not None, "invalid expected root")
    require(path.is_file() and not path.is_symlink(), "invalid evidence path")
    with path.open("rb") as stream:
        blob = stream.read(MAX_BYTES + 1)
    require(len(blob) <= MAX_BYTES and contracts.sha(blob) == root, "root mismatch")
    raw = unzip(blob)
    pack = contracts.decode(raw)
    require(type(pack) is dict and pack.get("sources") == sources(), "source mismatch")
    expected = evidence(pack["models"], pack["labs"])
    require(contracts.wire(expected) == raw, "noncanonical pack or incorrect summary")
    if labs:
        again = parts.run_labs(choices(pack["models"]))
        require(contracts.wire(again) == contracts.wire(pack["labs"]), "a lab differs")
    keys = ("summary", "used", "primary")
    return dict(verified=True, labs_replayed=labs, root=root) | {
        k: expected[k] for k in keys
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("folder", type=Path)
    make.add_argument("pack", type=Path)
    look = commands.add_parser("verify")
    look.add_argument("pack", type=Path)
    look.add_argument("--expected-root", required=True)
    look.add_argument("--replay", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            result = build(args.folder, args.pack)
        else:
            result = verify(args.pack, args.expected_root, args.replay)
    except (
        OSError,
        EOFError,
        RuntimeError,
        ValueError,
        KeyError,
        TypeError,
        zlib.error,
    ) as exc:
        detail = str(exc) if isinstance(exc, PackError) else type(exc).__name__
        print(f"live OpenAI {args.command} failed ({detail})", file=sys.stderr)
        return 1
    print(contracts.wire(result).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

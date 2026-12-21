"""Capture or replay a bounded, synthetic Phase 21 comparison on fresh databases."""

import argparse
import gzip
import io
import platform
import re
import sqlite3
import sys
import zlib
from pathlib import Path

from predecessor import DOCS, HERE, PRIOR, ROOT, contracts
from scoring import ProtocolError, require, summarize
from study import execute

SCHEMA = "simurgh.capacity.v1"
MAX_PACK = 1_000_000
MAX_JSON = 2_000_000


def sources() -> dict[str, str]:
    paths = [
        DOCS / "PROTOCOL.md",
        *(
            HERE / name
            for name in (
                "capacity.py",
                "predecessor.py",
                "study.py",
                "scoring.py",
                "replay.py",
            )
        ),
        *(PRIOR / name for name in ("ledger.py", "contracts.py", "receivers.py")),
    ]
    return {
        path.relative_to(ROOT).as_posix(): contracts.sha(path.read_bytes())
        for path in paths
    }


def evidence(rows: list[dict], inputs: dict[str, str]) -> dict:
    return dict(
        schema=SCHEMA,
        sources=inputs,
        model_inference=False,
        summary=summarize(rows),
        rows=rows,
    )


def capture(path: Path) -> dict:
    inputs = sources()
    payload = evidence(execute(), inputs)
    require(inputs == sources(), "source changed during run")
    raw = contracts.wire(payload)
    blob = gzip.compress(raw, mtime=0)
    require(len(raw) <= MAX_JSON and len(blob) <= MAX_PACK, "capture exceeds limit")
    # No host stores or mutable output directories enter the pack.
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(root=contracts.sha(blob), summary=payload["summary"], captured=True)


def read(path: Path, root: str) -> dict:
    require(re.fullmatch("[0-9a-f]{64}", root) is not None, "invalid expected root")
    require(path.is_file() and not path.is_symlink(), "invalid evidence path")
    with path.open("rb") as stream:
        blob = stream.read(MAX_PACK + 1)
    require(len(blob) <= MAX_PACK and contracts.sha(blob) == root, "root mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        raw = stream.read(MAX_JSON + 1)
    require(len(raw) <= MAX_JSON, "expanded size limit")
    pack = contracts.decode(raw)
    require(type(pack) is dict and pack.get("sources") == sources(), "source mismatch")
    expected = evidence(pack.get("rows"), pack["sources"])
    require(contracts.wire(expected) == raw, "noncanonical pack or incorrect summary")
    return pack


def verify(path: Path, root: str) -> dict:
    pack = read(path, root)
    observed = execute()
    require(pack["sources"] == sources(), "source changed during replay")
    require(len(observed) == len(pack["rows"]), "incomplete replay")
    for i, (actual, saved) in enumerate(zip(observed, pack["rows"], strict=True)):
        require(
            contracts.wire(actual) == contracts.wire(saved),
            f"replay differs at pair {i}",
        )
    return dict(verified=True, replayed=True, root=root, summary=pack["summary"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("capture").add_argument("pack", type=Path)
    check = commands.add_parser("verify")
    check.add_argument("pack", type=Path)
    check.add_argument("--expected-root", required=True)
    args = parser.parse_args()
    try:
        result = (
            capture(args.pack)
            if args.command == "capture"
            else verify(args.pack, args.expected_root)
        )
        result.update(
            model_inference=False,
            python=platform.python_version(),
            system=platform.system(),
            machine=platform.machine(),
            sqlite=sqlite3.sqlite_version,
        )
        print(contracts.wire(result).decode())
        return 0
    except (
        OSError,
        EOFError,
        RuntimeError,
        ValueError,
        KeyError,
        TypeError,
        OverflowError,
        RecursionError,
        sqlite3.Error,
        zlib.error,
    ) as exc:
        # Never print submitted action bodies, turn handles or storage contents.
        detail = str(exc) if isinstance(exc, ProtocolError) else type(exc).__name__
        print(f"Phase 21 {args.command} failed ({detail})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

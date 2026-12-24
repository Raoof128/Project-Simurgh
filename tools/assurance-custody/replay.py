"""Capture the Phase 23 labs, or rerun them and compare with a saved pack."""

import argparse
import asyncio
import gzip
import io
import platform
import re
import sqlite3
import subprocess
import sys
import zlib
from pathlib import Path

from custody import QUEUE, Denied, Unavailable, contracts
from study import HERE, cases, execute, summarize

ROOT = HERE.parents[1]
DOCS = ROOT / "docs/research/custody-phase-23"
SCHEMA = "simurgh.custody.v1"
MAX_BYTES = 2_000_000


class PackError(ValueError):
    """A failed check whose text is safe to print."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise PackError(message)


def sources() -> dict[str, str]:
    queue = ("case_study", "cluster", "fleet", "network", "safety_case", "stores")
    paths = [
        DOCS / "PROTOCOL.md",
        Path(contracts.__file__).resolve(),
        *(QUEUE / f"{name}.py" for name in queue),
        *(HERE / name for name in ("custody.py", "study.py", "replay.py")),
    ]
    return {
        path.relative_to(ROOT).as_posix(): contracts.sha(path.read_bytes())
        for path in paths
    }


def evidence(rows: list[dict], inputs: dict[str, str]) -> dict:
    require([row["case"] for row in rows] == cases(), "incomplete or reordered cases")
    return dict(
        schema=SCHEMA,
        sources=inputs,
        model_inference=False,
        summary=summarize(rows),
        rows=rows,
    )


def capture(path: Path) -> dict:
    inputs = sources()
    payload = evidence(asyncio.run(execute()), inputs)
    require(inputs == sources(), "source changed during run")
    blob = gzip.compress(contracts.wire(payload), mtime=0)
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(captured=True, root=contracts.sha(blob), summary=payload["summary"])


def read(path: Path, root: str) -> dict:
    require(re.fullmatch("[0-9a-f]{64}", root) is not None, "invalid expected root")
    require(path.is_file() and not path.is_symlink(), "invalid evidence path")
    with path.open("rb") as stream:
        blob = stream.read(MAX_BYTES + 1)
    require(len(blob) <= MAX_BYTES and contracts.sha(blob) == root, "root mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "expanded size limit")
    pack = contracts.decode(raw)
    require(type(pack) is dict and pack.get("sources") == sources(), "source mismatch")
    expected = evidence(pack["rows"], pack["sources"])
    require(contracts.wire(expected) == raw, "noncanonical pack or incorrect summary")
    return pack


def verify(path: Path, root: str) -> dict:
    pack = read(path, root)
    observed = asyncio.run(execute())
    require(pack["sources"] == sources(), "source changed during replay")
    for actual, saved in zip(observed, pack["rows"], strict=True):
        same = contracts.wire(actual) == contracts.wire(saved)
        name = "/".join(saved["case"].values())
        require(same, f"replay differs at {name}")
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
        if args.command == "capture":
            result = capture(args.pack)
        else:
            result = verify(args.pack, args.expected_root)
    except (
        OSError,
        EOFError,
        RuntimeError,
        ValueError,
        KeyError,
        TypeError,
        Denied,
        Unavailable,
        sqlite3.Error,
        subprocess.SubprocessError,
        zlib.error,
    ) as exc:
        detail = str(exc) if isinstance(exc, PackError) else type(exc).__name__
        print(f"Phase 23 {args.command} failed ({detail})", file=sys.stderr)
        return 1
    result.update(
        model_inference=False,
        python=platform.python_version(),
        system=platform.system(),
        machine=platform.machine(),
        sqlite=sqlite3.sqlite_version,
    )
    print(contracts.wire(result).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

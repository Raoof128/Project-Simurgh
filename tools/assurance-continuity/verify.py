"""Check a pinned artifact. --replay re-executes all gates with no credentials."""

import argparse
import sqlite3
import sys
import tempfile
import zlib
from pathlib import Path

from contracts import wire
from evidence import read_pack, validate
from score import require


def verify(path: Path, expected_root: str, replay: bool) -> dict:
    data = read_pack(path, expected_root)
    result = validate(data)
    if replay:
        from runner import execute

        with tempfile.TemporaryDirectory() as tmp:
            observed = execute(data["mode"], Path(tmp) / "fresh")
            require(wire(observed) == wire(data["suites"]), "different execution")
    return dict(
        verified=True,
        replayed=replay,
        model_inference=False,
        root=expected_root,
        summary=result,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("--expected-root", required=True)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    try:
        print(wire(verify(args.pack, args.expected_root, args.replay)).decode())
        return 0
    except (
        ValueError,
        OSError,
        TypeError,
        KeyError,
        IndexError,
        EOFError,
        RecursionError,
        RuntimeError,
        sqlite3.Error,
        zlib.error,
    ) as exc:
        print(f"Verification failed ({type(exc).__name__})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

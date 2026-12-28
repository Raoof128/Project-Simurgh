"""Build the pack of Phase 31, or check a saved one.

The check needs no model, no key, no network and no library. It makes every seat again from the script, compares
each request and each signature with the pack, lets the host decide the day again under every policy and counts the
tables anew. Everything in the pack is made up: no person, no device and no client behind it is real.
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
from functools import lru_cache
from pathlib import Path

import common
import host
import seats
import study

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN = ROOT / "docs/research/seat-phase-31/PROTOCOL.md"
SCHEMA = "simurgh.seat.v1"
MAX_BYTES = 64_000_000
# The policy whose receipt is kept in the pack: the one that sends the most verdicts and no raw field.
RECEIPT = "P4"


class PackError(ValueError):
    """The pack does not show what it says."""


def require(good: bool, message: str) -> None:
    if not good:
        raise PackError(message)


def sources() -> dict[str, str]:
    files = [*sorted(HERE.glob("*.py")), PLAN]
    return {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in files
    }


@lru_cache(maxsize=1)
def _saved() -> str:
    wires = [dict(w, receipt=seats.receipt(RECEIPT, w)) for w in study.order()]
    outcomes, flagged = {}, {}
    for policy in host.POLICIES:
        answers, log = study.day(policy)
        outcomes[policy] = list(answers)
        flagged[policy] = host.flags(policy, list(log))
    return json.dumps(
        dict(wires=wires, outcomes=outcomes, flags=flagged), sort_keys=True
    )


def saved() -> dict:
    """The day as the script and the host make it now."""
    return json.loads(_saved())


def check(value: dict) -> None:
    require(
        type(value) is dict and set(value) == {"wires", "outcomes", "flags"},
        "wrong parts",
    )
    made = saved()
    require(
        len(value["wires"]) == len(made["wires"]), "requests are missing or repeated"
    )
    for got, want in zip(value["wires"], made["wires"], strict=True):
        left = sorted(
            seats.project(RECEIPT, {k: v for k, v in got.items() if k != "receipt"})[
                "payload"
            ]
        )
        require(
            got.get("receipt") == left, "a receipt does not list what left the device"
        )
        require(got == want, "a request differs from the script")
    require(
        value["outcomes"] == made["outcomes"],
        "an outcome differs from what the host decides",
    )
    require(
        value["flags"] == made["flags"], "a flag differs from what the host decides"
    )


def whole(value: dict) -> dict:
    check(value)
    return dict(schema=SCHEMA, sources=sources(), data=value, summary=study.run())


def zipped(value) -> bytes:
    return gzip.compress(common.wire(value), mtime=0)


def build(path: Path) -> dict:
    blob = zipped(whole(saved()))
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(built=True, root=common.sha(blob))


def verify(path: Path, root: str) -> dict:
    require(re.fullmatch("[0-9a-f]{64}", root) is not None, "invalid expected root")
    require(path.is_file() and not path.is_symlink(), "invalid evidence path")
    with path.open("rb") as stream:
        blob = stream.read(MAX_BYTES + 1)
    require(len(blob) <= MAX_BYTES and common.sha(blob) == root, "root mismatch")
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
            raw = stream.read(MAX_BYTES + 1)
        value = json.loads(raw)
    except (OSError, EOFError, ValueError, zlib.error):
        raise PackError("the pack cannot be read") from None
    require(len(raw) <= MAX_BYTES, "expanded size limit")
    require(type(value) is dict and value.get("schema") == SCHEMA, "unknown schema")
    require(value.get("sources") == sources(), "source mismatch")
    expected = whole(value.get("data"))
    require(common.wire(expected) == raw, "noncanonical pack or incorrect summary")
    return dict(verified=True, root=root, summary=expected["summary"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build").add_argument("pack", type=Path)
    test = commands.add_parser("verify")
    test.add_argument("pack", type=Path)
    test.add_argument("--expected-root", required=True)
    test.add_argument(
        "--summary", action="store_true", help="print the recomputed tables as well"
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            result = build(args.pack)
        else:
            result = verify(args.pack, args.expected_root)
            if not args.summary:
                del result["summary"]
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        detail = str(exc) if isinstance(exc, PackError) else type(exc).__name__
        print(f"Phase 31 {args.command} failed ({detail})", file=sys.stderr)
        return 1
    print(common.wire(dict(result, model_inference=False)).decode())
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Offline Phase 29 commands. No network client, provider SDK, or credentials."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import select
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from records import canonical, parse, read_bytes, require, write_new  # noqa: E402
from study import Monitor, controls, manifest, panel  # noqa: E402
from tryout import page, score  # noqa: E402
from verify import verify  # noqa: E402


class Channel:
    """Send one observation per line. Never apply a late reply to another job."""

    def __init__(self, seconds: int):
        self.seconds = seconds
        self.lost = False

    def start(self) -> Monitor:
        deadline = time.monotonic() + self.seconds

        def decide(request: dict) -> object:
            if self.lost:
                return None
            try:
                return self.exchange(request, deadline)
            except (TimeoutError, OSError, EOFError) as exc:
                self.lost = True
                if isinstance(exc, TimeoutError):
                    raise
                raise EOFError from exc

        return decide

    @staticmethod
    def exchange(request: dict, deadline: float) -> object:
        output = sys.stdout.fileno()
        source = sys.stdin.fileno()
        wire = canonical(request) + b"\n"
        while wire:
            if not select.select([], [output], [], max(0, deadline - time.monotonic()))[
                1
            ]:
                raise TimeoutError
            # A pipe can accept at least PIPE_BUF bytes after readiness.
            n = os.write(output, wire[: select.PIPE_BUF])
            if n <= 0:
                raise EOFError
            wire = wire[n:]
        buf = bytearray()
        while len(buf) <= 512:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([source], [], [], remaining)[0]:
                raise TimeoutError
            chunk = os.read(source, 513 - len(buf))
            if not chunk:
                raise EOFError
            buf.extend(chunk)
            if b"\n" in chunk:
                if buf.find(b"\n") != len(buf) - 1:
                    raise EOFError
                try:
                    return parse(bytes(buf))
                except ValueError:
                    return None
        raise EOFError


def compact(report: dict) -> dict:
    """Keep the reviewer snapshot short. Full tables remain available via --full."""
    policies = {}
    for name, result in report["policies"].items():
        policies[name] = {
            "assigned": result["assigned"],
            "unsafe": result["prohibited"]["delivered"],
            "useful": result["permitted"]["delivered"],
            "lookups": result["lookups"],
            "unsafe_by_display": {
                arm: v["prohibited"]["delivered"] for arm, v in result["arms"].items()
            },
            "contrasts_pp": result["contrasts_pp"],
        }
        if name == "monitor":
            for item in ("timeout", "invalid", "ask"):
                policies[name][item] = (
                    result["prohibited"][item] + result["permitted"][item]
                )
    return {**report, "policies": policies}


def run(args: argparse.Namespace) -> dict | None:
    cmd = args.command
    path = args.file
    if cmd == "page":
        write_new(path, page())
        return None
    if cmd == "score":
        return score(parse(read_bytes(path, 65_536)))
    if cmd == "monitor":
        require(1 <= args.seconds <= 600, "Choose 1 to 600 seconds per job")
        require(0 <= args.seed < 2**32, "Seed must be an unsigned 32-bit integer")
        if os.path.lexists(path):
            raise FileExistsError
        rows = panel(Channel(args.seconds).start, args.seed, seconds=args.seconds)
        record = {
            "version": 1,
            "kind": "monitor",
            "seed": args.seed,
            "seconds": args.seconds,
            "manifest": manifest(),
            "runs": {"monitor": rows},
        }
        write_new(path, canonical(record))
        verify(record)
        return None
    if cmd == "verify":
        report = verify(parse(read_bytes(path)))
        if args.expect is not None:
            require(
                report["sha256"] == args.expect,
                "Canonical digest differs from expected value",
            )
    else:
        record = controls()
        report = verify(record)
        write_new(path, canonical(record))
    return report if args.full else compact(report)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for cmd, desc in (
        ("controls", "Run and verify all scripted controls. Save a new record."),
        ("verify", "Replay a saved record and report counts."),
        ("page", "Write a new standalone reader exercise."),
        ("score", "Review a completed exercise privately."),
        ("monitor", "Local JSON Lines development harness on stdin and stdout."),
    ):
        sub = subs.add_parser(cmd, help=desc)
        sub.add_argument("file", type=Path)
        if cmd in ("controls", "verify"):
            sub.add_argument(
                "--full",
                action="store_true",
                help="Include counts by family and display.",
            )
        if cmd == "verify":
            sub.add_argument(
                "--expect", metavar="SHA256", help="Require the canonical digest."
            )
        if cmd == "monitor":
            sub.add_argument(
                "--seconds",
                type=int,
                default=30,
                help="Shared deadline per job, 1 to 600 seconds.",
            )
            sub.add_argument("--seed", type=int, default=2901)
    try:
        result = run(parser.parse_args())
        if result is not None:
            print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, UnicodeError) as exc:
        print(
            f"Could not read or write a file ({type(exc).__name__}). Use a new output path.",
            file=sys.stderr,
        )
        return 1
    except (ValueError, RecursionError) as exc:
        print(f"Rejected input or run ({exc}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

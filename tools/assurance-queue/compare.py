"""Check the recorded root and rerun delivery with fresh services and credentials."""

import argparse
import asyncio
import gzip
import io
import json
from pathlib import Path

from e2e import EXPECTED, require, run, sources
from stores import contracts


def outcomes(data: dict) -> dict:
    """Ignore elapsed time, worker choice and relative order of independent deliveries."""
    rows = data["rows"]
    require(set(rows) == EXPECTED and len(rows) == 30, "wrong task inventory")
    require(
        data["schema"] == "simurgh.queue.v1" and data["sources"] == sources(),
        "input drift",
    )
    summary = dict(data["summary"])
    summary.pop("elapsed_ms")
    require(
        summary == dict(tasks=30, cancellation_survivors=8, arrivals=43, unknown=1),
        "unexpected totals",
    )
    values = {}
    for name, row in rows.items():
        host, sink = row["host"], row["receiver"]
        jobs = {}
        for job in host["jobs"]:
            key = job["key"]
            require(key not in jobs, "duplicate job")
            jobs[key] = dict(
                state=job["state"],
                attempts=job["attempts"],
                withdrawn=job["withdrawn"],
                proposals=job["proposals"],
                steps=[e["kind"] for e in host["events"] if e["key"] == key],
            )
        require(set(jobs) == {"A", "B"} and host["task"] == name, "unbound job")
        values[name] = dict(
            jobs=jobs,
            workflow=host["workflow"],
            family=host["family"],
            slots=host["slots"],
            order=host["ordering"],
            charged=host["charged"],
            effects=sink["effects"],
            arrivals=sorted((v["key"], v["status"]) for v in sink["arrivals"]),
        )
    return values


def read_capture(path: Path, digest: str) -> dict:
    with path.open("rb") as f:
        blob = f.read(1_000_001)
    require(
        len(blob) <= 1_000_000 and contracts.sha(blob) == digest, "wrong capture digest"
    )
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:
        raw = f.read(2_000_001)
    require(len(raw) <= 2_000_000, "expanded limit")
    data = contracts.decode(raw)
    require(contracts.wire(data) == raw, "noncanonical capture")
    return outcomes(data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--expected-root", required=True)
    args = parser.parse_args()
    saved = read_capture(args.capture, args.expected_root)
    fresh = asyncio.run(run())
    actual = outcomes(fresh)
    for name in sorted(EXPECTED):
        require(
            contracts.wire(saved[name]) == contracts.wire(actual[name]),
            f"changed outcome {name}",
        )
    print(
        json.dumps(
            dict(verified=True, root=args.expected_root, **fresh["summary"]),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()

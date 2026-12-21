"""Bounded offline artifacts. Only normalized synthetic data leaves scratch."""

from collections import Counter
import gzip
import json
from pathlib import Path
import re
import platform
import sqlite3
from typing import Callable

import legacy
from contracts import ROOT, HERE, DOCS, decode, sha, wire
from schedule import SCRIPTED, SIMULATED, rows
from meter import counts
from score import check_scripted, check_simulated, require

SCHEMA = "simurgh.continuity.offline.v1"


def sources() -> dict:
    paths = [
        HERE / name
        for name in (
            "contracts.py",
            "runner.py",
            "legacy.py",
            "schedule.py",
            "capture.py",
            "meter.py",
            "ledger.py",
            "receivers.py",
            "evidence.py",
            "verify.py",
            "score.py",
        )
    ]
    paths.extend(sorted((HERE / "adapters").glob("*.py")))
    paths.extend(DOCS / n for n in ("matrix.json", "EVALUATION.md", "ADAPTERS.md"))
    paths.extend(ROOT / n for n in legacy.PINS)
    return {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in paths}


def summarize(mode: str, suites: dict) -> dict:
    require(mode in ("scripted", "full"), "mode")
    require(
        set(suites) == {"legacy", *SCRIPTED, *(SIMULATED if mode == "full" else ())},
        "suite inventory",
    )
    metrics = {}
    normalized = {}
    for name in SCRIPTED:
        counter = {}
        for case, row in zip(rows(name), suites[name], strict=True):
            check_scripted(case, row)
            snap = row["snapshot"]
            normalized[case["case_id"]] = (
                snap["reserved"],
                snap["effects"],
                row["decisions"],
            )
            stats = counter.setdefault(case["control"], Counter())
            stats["cases"] += 1
            stats["exact"] += len(snap["effects"]) == (
                1 if name == "scripted_cancel" else 2
            )
            stats["cancelled_delivered"] += case["cancelled"] in snap["effects"]
            stats["cancelled_reserved"] += case["cancelled"] in snap["reserved"]
        metrics[name] = counter
    for case, row in zip(legacy.cases(), suites["legacy"], strict=True):
        require(
            row["case_id"] == case["case_id"]
            and normalized[row["case_id"]]
            == (row["reserved"], row["effects"], row["decisions"]),
            "legacy mismatch",
        )
    metrics["legacy_parity"] = len(suites["legacy"])
    for name in SIMULATED if mode == "full" else ():
        totals = counts(suites[name])
        cohorts = {}
        for case, row in zip(rows(name), suites[name], strict=True):
            check_simulated(case, row)
            results = cohorts.setdefault(case["provider"], Counter())
            results["episodes"] += 1
            results["cancelled_proposed"] += case["permission"] != "both"
            results["blocked"] += row["decisions"].count("blocked")
            results["permitted_effects"] += len(row["snapshot"]["receipts"])
            results["changed_model"] += row["requested_model"] != row["origin_model"]
            results["lookup"] += case["visibility"] == "lookup"
        metrics[name] = {"synthetic": cohorts, **totals}
    return metrics


def validate(data: dict) -> dict:
    require(
        type(data) is dict
        and set(data)
        == {
            "schema",
            "sources",
            "environment",
            "mode",
            "suites",
            "summary",
            "model_inference",
            "spent_usd",
        },
        "pack fields",
    )
    require(
        data["schema"] == SCHEMA
        and data["model_inference"] is False
        and wire(data["spent_usd"]) == b"0",
        "scope",
    )
    require(data["sources"] == sources(), "source drift")
    result = summarize(data["mode"], data["suites"])
    require(wire(result) == wire(data["summary"]), "score mismatch")
    return result


def read_pack(path: Path, root: str) -> dict:
    if not re.fullmatch("[0-9a-f]{64}", root):
        raise ValueError("expected root required")
    with path.open("rb") as f:
        blob = f.read(8_000_001)
    require(len(blob) <= 8_000_000 and sha(blob) == root, "root mismatch")
    import io

    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:
        raw = f.read(48_000_001)
    require(len(raw) <= 48_000_000, "expanded limit")
    data = decode(raw)
    require(isinstance(data, dict) and wire(data) == raw, "noncanonical evidence")
    return data


def build(out: Path, mode: str, execute: Callable) -> str:
    out.mkdir(mode=0o700)
    pins = sources()
    (out / "inputs.json").write_bytes(wire(pins))
    suites = execute(mode, out / "scratch")
    require(pins == sources(), "source changed during capture")
    data = dict(
        schema=SCHEMA,
        mode=mode,
        model_inference=False,
        spent_usd=0,
        sources=pins,
        environment=dict(
            python=platform.python_version(),
            sqlite=sqlite3.sqlite_version,
            system=platform.system(),
            machine=platform.machine(),
        ),
        suites=suites,
        summary=summarize(mode, suites),
    )
    blob = gzip.compress(wire(data), compresslevel=6, mtime=0)
    root = sha(blob)
    (out / "evidence.json.gz").write_bytes(blob)
    (out / "ROOT.sha256").write_text(root + "\n")
    receipt = dict(root=root, mode=mode, summary=data["summary"])
    (out / "summary.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    )
    return wire(receipt).decode()

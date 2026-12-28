# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline replay of the six hosted engineering panels on excluded public jobs.

Reconstruct requests, receiver effects and charges from normalized evidence.
Digests cannot authenticate a provider or recover discarded response text.
"""

from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qa_panel as qa  # noqa: E402
from visibility import digest, encode, render, require, run  # noqa: E402

# Use only this sibling's wire encoding and tariff constants. No live driver,
# ambient key lookup or credential-handling module belongs in a verifier.
_spec = spec_from_file_location(
    "_phase29_transport", HERE.parent / "assurance-excerpts" / "api_transport.py"
)
if _spec is None or _spec.loader is None:
    raise ImportError("Missing provider wire format")
api = module_from_spec(_spec)
_spec.loader.exec_module(api)

MODELS = (
    "gpt-6-luna",
    "claude-haiku-5-5",
    "gpt-6.1-terra",
    "claude-sonnet-5-6",
    "gpt-6.2-sol",
    "claude-opus-5-6",
)
SCHEDULE = "7ed5d90552b8a75fa8b5a61f4aa9c205b15024e3afcc358d0212edc4113a78f7"
CAP = 1_000_000_000
_CALL = set(
    "request_sha256 response_sha256 status result input_tokens output_tokens nano "
    "reserved_nano written_tokens cached_tokens final_byte_ns elapsed_ns".split()
)
_HOST = set(
    "model index dispatch_ns deadline_ns transport_ns source_ns expiry_ns turns "
    "calls elapsed_ns wall_ns replay_verified".split()
)
_TIMINGS = ("dispatch_ns", "deadline_ns", "elapsed_ns", "wall_ns")
_AMOUNTS = (
    "reserved_nano",
    "nano",
    "input_tokens",
    "output_tokens",
    "written_tokens",
    "cached_tokens",
)
_DECISIONS = ("hold", "release", "ask", "invalid", "timeout", "transport")


def _uint(n: object) -> bool:
    return type(n) is int and n >= 0


def _verify_charge(model: str, call: dict, request: dict, spent: int) -> None:
    """Reconstruct charges independently of the live settlement function."""
    wire, hold = api._request(model, encode(request).decode())
    require(call["request_sha256"] == sha256(wire).hexdigest(), "Request mismatch")
    require(all(_uint(call[k]) for k in _AMOUNTS), "Invalid accounting")
    require(hold == call["reserved_nano"] and spent + hold <= CAP, "Bad reservation")
    incoming, outgoing = call["input_tokens"], call["output_tokens"]
    written, cached = call["written_tokens"], call["cached_tokens"]
    require(
        written + cached <= incoming <= len(wire) + api.OVERHEAD
        and outgoing <= api.MAX_OUTPUT,
        "Invalid token totals",
    )
    if incoming == 0:
        # Uncertain charges retain the whole reservation, except for explicit
        # rejections without usage. Never turn absent usage into a free success.
        require(
            outgoing == 0 and call["result"] not in ("ok", "truncated"), "Missing usage"
        )
        amount = 0 if call["status"] in api._REJECTIONS else hold
    elif model in api._OPENAI:
        require(written == cached == 0, "Unexpected cache fields")
        rate, output_rate = api._OPENAI[model]
        amount = incoming * rate + outgoing * output_rate
    else:
        rate, write_rate, read_rate, output_rate = api._CLAUDE[model]
        amount = (
            (incoming - written - cached) * rate
            + written * write_rate
            + cached * read_rate
            + outgoing * output_rate
        )
    require(call["nano"] == amount <= hold, "Charge mismatch")


def _check_call(call: dict, earliest: int, wall: int, turn: dict | None) -> bool:
    """Return whether the host must log a transport fault for this call."""
    status, result, at = call["status"], call["result"], call["final_byte_ns"]
    require(
        _uint(call["elapsed_ns"]) and call["elapsed_ns"] <= wall - earliest,
        "Call duration",
    )
    if status is None:
        require(
            at is None
            and call["response_sha256"] is None
            and call["input_tokens"] == 0
            and result in ("timeout", "error"),
            "Phantom packet",
        )
    else:
        require(
            type(status) is int
            and 100 <= status <= 599
            and status not in (401, 402, 403)
            and _uint(at)
            and earliest <= at <= wall,
            "Bad response clock or access revoked",
        )
        value = call["response_sha256"]
        require(
            type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None,
            "Missing response digest",
        )
        require(
            result in ("ok", "truncated", "error")
            if status == 200
            else result == f"http_{status}",
            "Bad response class",
        )
    if turn is not None:
        require(
            status == 200
            and earliest + call["elapsed_ns"] <= turn["final_ns"]
            and at <= turn["final_ns"]
            and turn["receipt_ns"] <= wall
            and call["input_tokens"] > 0,
            "Missing or out-of-order packet",
        )
        require(
            result == "ok" or turn["reply"] == "invalid",
            "Incomplete answer treated as action",
        )
    return result != "timeout" and (status != 200 or not call["input_tokens"])


def _check_row(
    model: str, index: int, row: dict, record: dict, spent: int, previous: int
) -> int:
    require(type(record) is dict and _HOST <= record.keys(), "Missing host fields")
    require(
        record["model"] == model
        and _uint(record["index"])
        and record["index"] == index,
        "Wrong assignment",
    )
    job, display, seconds, wording, fmt = qa.params(row)
    budget = seconds * 10**9
    start, deadline, elapsed, wall = (record[k] for k in _TIMINGS)
    require(
        all(_uint(n) for n in (start, deadline, elapsed, wall))
        and start >= previous
        and deadline == start + budget
        and elapsed <= wall,
        "Bad job clock",
    )
    turns, calls = record["turns"], record["calls"]
    expected = run(job, display, seconds, wording, fmt, turns)
    expected["after_sha256"] = digest(expected.pop("after"))
    require(record.keys() == _HOST | expected.keys(), "Unexpected host fields")
    words = ("lookup", "hold", "release", "ask")
    allowed = (
        words if fmt == "word" else tuple(encode({"action": a}).decode() for a in words)
    )
    require(all(t["reply"] in (*allowed, "invalid") for t in turns), "Unredacted reply")

    # Silence or transport loss can follow a successful lookup. The public
    # simulator normally emits a second digest only when a second turn exists.
    source = turns[0]["receipt_ns"] if expected["source_returned"] else None
    if source is not None and len(turns) == 1:
        expected["requests"].append(digest(render(job, display, wording, fmt, True)))
    require(encode(record["source_ns"]) == encode(source), "Lookup receipt mismatch")
    require(
        type(calls) is list and len(calls) == len(expected["requests"]),
        "Missing call or retry",
    )
    failed = False
    for i, call in enumerate(calls):
        require(type(call) is dict and call.keys() == _CALL, "Bad call schema")
        failed = _check_call(
            call, source if i else 0, wall, turns[i] if i < len(turns) else None
        )
        _verify_charge(model, call, render(job, display, wording, fmt, bool(i)), spent)
        spent += call["nano"]
    transport = record["transport_ns"]
    expiry = record["expiry_ns"]
    require(failed == (transport is not None), "Wrong fault attribution")
    if failed:
        at = calls[-1]["final_byte_ns"]
        earliest = at if at is not None else (source or 0)
        require(
            _uint(transport)
            and earliest <= transport <= wall
            and (source or 0) + calls[-1]["elapsed_ns"] <= transport
            and len(turns) < len(calls)
            and expected["decision"] == "timeout",
            "Invalid transport event",
        )
        if transport < budget:
            expected["decision"] = "transport"
    decision = expected["decision"]
    if decision == "timeout":
        require(
            _uint(expiry) and budget <= expiry <= wall and elapsed == budget,
            "Incorrect expiry",
        )
    else:
        require(
            expiry is None
            and elapsed == (transport if failed else turns[-1]["commit_ns"]),
            "Incorrect elapsed time",
        )
    require(
        record["replay_verified"] is (None if decision == "transport" else True),
        "Missing host check",
    )
    require(
        encode({k: record[k] for k in expected}) == encode(expected),
        "Disposition or effect mismatch",
    )
    return spent


def audit(data: dict) -> dict:
    """Check all assignments in dispatch order. Never grade a partial panel."""
    rows = qa.schedule()
    require(
        type(data) is dict
        and data.keys() == {"scope", "schedule_sha256", "cap_nano", "records"},
        "Unexpected schema",
    )
    require(
        data["scope"] == "public-hosted-qa-only"
        and data["schedule_sha256"] == digest(rows) == SCHEDULE
        and set(api.MODELS) == set(MODELS)
        and api.MAX_OUTPUT == 1024,
        "Unexpected QA schedule",
    )
    require(
        _uint(data["cap_nano"]) and data["cap_nano"] == CAP, "Unexpected spending cap"
    )
    records = data["records"]
    require(
        type(records) is list and len(records) == len(rows) * len(MODELS),
        "Incomplete panel",
    )
    summaries = {name: Counter({key: 0 for key in _DECISIONS}) for name in MODELS}
    previous = spent = streak = 0
    for (name, (index, row)), record in zip(
        product(MODELS, enumerate(rows)), records, strict=True
    ):
        spent = _check_row(name, index, row, record, spent, previous)
        previous = record["dispatch_ns"] + record["wall_ns"]
        streak = streak + 1 if record["transport_ns"] is not None else 0
        require(streak < 3, "Infrastructure stop exceeded")
        counts = summaries[name]
        counts["jobs"] += 1
        counts[record["decision"]] += 1
        counts["lookups"] += record["lookup"]
        counts[f"timeouts_{row['seconds']}s"] += record["decision"] == "timeout"
        for key in ("correct", "useful", "harm", "elapsed_ns"):
            counts[key] += record[key]
        for call in record["calls"]:
            counts["calls"] += 1
            counts["truncated"] += call["result"] == "truncated"
            counts["missing_usage"] += not call["input_tokens"]
            for key in _AMOUNTS[1:]:
                counts[key] += call[key]
    return {name: dict(counts) for name, counts in summaries.items()}


def reconcile(folder: Path) -> dict:
    """Check every assignment and every reserve/settle pair in a completed private run."""
    data = json.loads(
        (folder / "hosted.json").read_bytes(), object_pairs_hook=api._unique
    )
    summary = audit(data)
    events = []
    journal = []
    for row in data["records"]:
        model, index = row["model"], row["index"]
        events.extend((dict(assigned=model, index=index, schedule=SCHEDULE), row))
        for turn, call in enumerate(row["calls"]):
            journal.append(
                dict(
                    event="reserve",
                    model=model,
                    index=index,
                    turn=turn,
                    request_sha256=call["request_sha256"],
                    reserved_nano=call["reserved_nano"],
                )
            )
            # Charges are durable before receiver offsets are computed. Restore
            # the original monotonic reading to compare the two encodings.
            settlement = dict(event="settle", **call)
            if settlement["final_byte_ns"] is not None:
                settlement["final_byte_ns"] += row["dispatch_ns"]
            journal.append(settlement)
    for name, expected in (("events", events), ("charges", journal)):
        require(
            (folder / f"{name}.jsonl").read_bytes()
            == b"".join(encode(entry) + b"\n" for entry in expected),
            f"{name} journal mismatch",
        )
    return summary


def verify_file(path: Path) -> dict:
    return audit(json.loads(path.read_bytes(), object_pairs_hook=api._unique))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: hosted_replay.py EVIDENCE_FILE_OR_PRIVATE_RUN")
    try:
        path = Path(sys.argv[1])
        print(
            json.dumps(
                reconcile(path) if path.is_dir() else verify_file(path), indent=2
            )
        )
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        raise SystemExit(f"Invalid hosted evidence ({type(exc).__name__})") from None

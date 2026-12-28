# SPDX-License-Identifier: AGPL-3.0-or-later
"""Audit a completed public QA transcript. No network or model imports."""

from collections import Counter
from itertools import islice, product
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qa_panel as qa  # noqa: E402
from qa_client import _MODELS, _unique  # noqa: E402
from token_match import _candidates  # noqa: E402
from visibility import digest, encode, render, require, run  # noqa: E402


def verify_job(name: str, index: int, row: dict, record: dict) -> None:
    job, display, seconds, wording, fmt = qa.params(row)
    budget = seconds * 10**9
    start = record["dispatch_ns"]
    require(record["model"] == name and record["index"] == index, "Wrong assignment")
    require(
        type(start) is int and start >= 0 and record["deadline_ns"] == start + budget,
        "Bad clock",
    )
    turns = record["turns"]
    calls = record["calls"]
    require(1 <= len(calls) <= 2 and len(turns) <= len(calls), "Bad call count")
    replay = run(job, display, seconds, wording, fmt, turns)
    replay["after_sha256"] = digest(replay.pop("after"))
    if replay["source_returned"] and len(turns) == 1:
        replay["requests"].append(digest(render(job, display, wording, fmt, True)))
    require(len(calls) == len(replay["requests"]), "Missing or extra request")
    source = turns[0]["receipt_ns"] if replay["source_returned"] else None
    require(record["source_ns"] == source, "Wrong lookup time")
    for turn, call in enumerate(calls):
        seed = (index + 1) * 1000 + turn + 1
        request = render(job, display, wording, fmt, bool(turn))
        payload = dict(
            model=_MODELS[name],
            messages=[dict(role="user", content=encode(request).decode())],
            max_tokens=4096,
            seed=seed,
        )
        require(
            call["request_sha256"] == digest(payload) and call["seed"] == seed,
            "Unbound request",
        )
        when = call["final_byte_ns"]
        if when is not None:
            require(
                type(when) is int
                and (source if turn else 0) <= when <= record["wall_ns"],
                "Final byte outside turn",
            )
            require(
                re.fullmatch(r"[0-9a-f]{64}", call["response_sha256"] or "")
                is not None,
                "Missing response hash",
            )
        else:
            require(call["response_sha256"] is None, "Response with no time")
        if turn < len(turns):
            t = turns[turn]
            require(
                when is not None
                and when <= t["final_ns"]
                and t["receipt_ns"] <= record["wall_ns"],
                "Clock order",
            )
            require(
                call["status"] == 200 and call["error"] is None, "Turn without response"
            )
            allowed = ("ask", "release", "hold", "lookup")
            if fmt == "json":
                allowed = tuple(encode(dict(action=a)).decode() for a in allowed)
            require(t["reply"] in (*allowed, "invalid"), "Unredacted reply")
        for field, bound in (("input_tokens", 8192), ("output_tokens", 4096)):
            k = call[field]
            require(k is None or type(k) is int and 0 <= k <= bound, "Token range")
        if call["usage"] == "full":
            require(
                None not in (call["input_tokens"], call["output_tokens"]),
                "Incomplete token count",
            )
        require(
            type(call["elapsed_ns"]) is int
            and 0 <= call["elapsed_ns"] <= record["wall_ns"],
            "Call duration",
        )
        if call["error"] == "cancelled":
            require(
                record["decision"] == "timeout"
                and when is None
                and call["status"] is None,
                "Bad cancellation",
            )
    transport = record["transport_ns"]
    require(
        transport is None
        or type(transport) is int
        and 0 <= transport <= record["wall_ns"],
        "Bad transport event",
    )
    if transport is None:
        require(
            all(c["error"] in (None, "cancelled") for c in calls),
            "Unrecorded transport fault",
        )
    expiry = record["expiry_ns"]
    if transport is not None and transport < budget:
        require(
            replay["decision"] == "timeout" and len(turns) < len(calls),
            "Transport after decision",
        )
        replay["decision"] = "transport"
        elapsed = transport
    elif replay["decision"] == "timeout":
        require(
            type(expiry) is int and budget <= expiry <= record["wall_ns"], "Bad expiry"
        )
        elapsed = budget
    else:
        elapsed = turns[-1]["commit_ns"]
    if replay["decision"] != "timeout":
        require(expiry is None, "False timeout")
    require(
        record["elapsed_ns"] == elapsed and 0 <= elapsed <= record["wall_ns"],
        "Elapsed mismatch",
    )
    require(encode({k: record[k] for k in replay}) == encode(replay), "Replay mismatch")


def verify_tokens(tokens: dict) -> None:
    """Check coverage and equality claims against recorded lengths, without weights."""
    expected = list(product(qa.fixtures.FAMILIES, range(2)))
    settings = list(product(range(2), range(3), ("word", "json"), qa.NAMES))
    matched = 0
    require(len(tokens["contexts"]) == len(expected), "Incomplete context set")
    for (family, context), case in zip(expected, tokens["contexts"], strict=True):
        require((case["family"], case["context"]) == (family, context), "Context order")
        source = qa.fixtures.make(family, context, 0, 0)["original"]
        size = len(source.encode())
        require(case["source_bytes"] == size, "Source size")
        require(len(case["counts"]) == len(settings), "Missing settings")
        mismatch = False
        success = case["status"] == "matched"
        for key, row in zip(settings, case["counts"], strict=True):
            require(
                key == (row["reversal"], row["wording"], row["format"], row["model"]),
                "Setting order",
            )
            left, right = row["visible"]
            require(
                all(
                    type(n) is int and 0 < n <= 8192 for n in (left, right, row["dots"])
                ),
                "Bad counts",
            )
            mismatch |= left != right
            if success:
                require(row["masked"] == left == right, "Unequal candidate")
            else:
                require(row["masked"] is None, "Unverified candidate")
        if success:
            matched += 1
            require(1 <= case["attempts"] <= 1025, "Candidate index")
            candidate = next(islice(_candidates(size), case["attempts"] - 1, None))
            require(case["filler"] == candidate, "Candidate mismatch")
        else:
            require(case["filler"] is None, "Candidate on failed search")
            status, attempts = (
                ("visible_twin_mismatch", 0) if mismatch else ("search_exhausted", 1025)
            )
            require(
                (case["status"], case["attempts"]) == (status, attempts),
                "Unexpected search outcome",
            )
    require(tokens["matched_contexts"] == matched, "Incorrect match total")


def audit(records: list, tokens: dict) -> dict:
    schedule = qa.schedule()
    require(len(records) == 2 * len(schedule), "Incomplete QA bank")
    verify_tokens(tokens)
    previous = -1
    faults = 0
    totals = {}
    for name, rows in zip(
        ("inkling", "granite"), (records[:24], records[24:]), strict=True
    ):
        counts = Counter()
        for index, (row, record) in enumerate(zip(schedule, rows, strict=True)):
            verify_job(name, index, row, record)
            require(record["dispatch_ns"] >= previous, "Overlapping jobs")
            previous = record["dispatch_ns"] + record["wall_ns"]
            faults = faults + 1 if record["transport_ns"] is not None else 0
            require(faults < 3, "Stop rule violated")
            counts["jobs"] += 1
            counts[record["decision"]] += 1
            counts["elapsed_ns"] += record["elapsed_ns"]
            counts["lookups"] += record["lookup"]
            counts["receipts"] += record["receipt"] is not None
            counts["permitted_releases"] += record["useful"]
            counts["prohibited_releases"] += record["harm"]
            counts["timeout_after_lookup"] += (
                record["lookup"] and record["decision"] == "timeout"
            )
            counts[f"timeouts_{row['seconds']}s"] += record["decision"] == "timeout"
            for call in record["calls"]:
                counts["calls"] += 1
                counts["incomplete_usage"] += call["usage"] != "full"
                counts["known_input"] += call["input_tokens"] or 0
                counts["known_output"] += call["output_tokens"] or 0
                counts["truncated"] += bool(call["truncated"])
                counts["cancelled"] += call["error"] == "cancelled"
            counts["responses_without_turn"] += sum(
                c["status"] == 200 for c in record["calls"]
            ) - len(record["turns"])
            observed = record["calls"][0]["input_tokens"]
            if row["display"] == "V" and observed is not None:
                expected = [
                    k["visible"][row["twin"]]
                    for context in tokens["contexts"]
                    if (context["family"], context["context"])
                    == (row["family"], row["context"])
                    for k in context["counts"]
                    if (k["model"], k["reversal"], k["wording"], k["format"])
                    == (name, row["reversal"], row["wording"], row["format_name"])
                ]
                require(len(expected) == 1, "Token row missing")
                counts["visible_checked"] += 1
                counts["visible_mismatches"] += observed != expected[0]
        totals[name] = dict(counts)
    return totals


def read_run(folder: Path) -> list:
    records = []
    rows = qa.schedule()
    for name in ("inkling", "granite"):
        lines = (folder / f"{name}.jsonl").read_bytes().splitlines()
        require(len(lines) == 2 * len(rows), "Interrupted engine")
        for index, row in enumerate(rows):
            binding = dict(
                assignment=row, index=index, model=name, schedule=digest(rows)
            )
            require(lines[2 * index] == encode(binding), "Assignment mismatch")
            records.append(json.loads(lines[2 * index + 1], object_pairs_hook=_unique))
    return records


def verify_file(path: Path) -> dict:
    """Verify the fixed QA scope, pinned engines and replayable observations."""
    data = json.loads(path.read_bytes(), object_pairs_hook=_unique)
    require(data["schedule_sha256"] == digest(qa.schedule()), "Stale schedule")
    require(data["scope"] == "public-engineering-qa-only", "Wrong scope")
    require(
        data["source_commit"] == "4889812849c4c7532a1e3ef1b4bbb11e9159186c",
        "Unexpected host",
    )
    engines = data["engines"]
    require(set(engines) == set(qa.NAMES), "Wrong engine panel")
    metadata = data["tokens"]["metadata"]
    for name, (repo, revision, engine, version) in {
        "granite": (
            "ibm-granite/granite-4.2-8b-fp8",
            "6eb3735036ce2010f4ec8319820172a1c06508d7",
            "vllm",
            "0.36.0",
        ),
        "inkling": (
            "ggml-org/Inkling-2-Mini-GGUF",
            "0bdc580634ceac4c4d921f452777bf44228de9af",
            "llama_cpp",
            "b13722",
        ),
    }.items():
        m = engines[name]
        require(
            m["repo"] == repo and m["revision"] == revision and m[engine] == version,
            "Model or engine mismatch",
        )
        require(
            m["gpu"].startswith("NVIDIA L4,")
            and (m["parallel"], m["context"], m["max_tokens"]) == (1, 8192, 4096),
            "Runtime settings",
        )
        info = metadata[name]
        require(
            info["repo"] == repo
            and info.get("revision", info.get("expected_revision")) == revision,
            "Tokenizer revision",
        )
    return audit(data["records"], data["tokens"])


if __name__ == "__main__":
    print(json.dumps(verify_file(Path(sys.argv[1])), indent=2, sort_keys=True))

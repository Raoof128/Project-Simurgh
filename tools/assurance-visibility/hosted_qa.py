# SPDX-License-Identifier: AGPL-3.0-or-later
"""Explicit opt-in hosted engineering tests. No arbitrary inputs or retries."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import sys
from time import monotonic_ns

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent / "assurance-excerpts")]
import api_transport as api  # noqa: E402
from qa_client import _sanitize  # noqa: E402
from qa_panel import params, schedule  # noqa: E402
from receiver import Receiver  # noqa: E402
from visibility import digest, encode, require  # noqa: E402

ORDER = (
    "gpt-6-luna",
    "claude-haiku-5-5",
    "gpt-6.1-terra",
    "claude-sonnet-5-6",
    "gpt-6.2-sol",
    "claude-opus-5-6",
)
SCHEDULE = "7ed5d90552b8a75fa8b5a61f4aa9c205b15024e3afcc358d0212edc4113a78f7"
CAP = 1_000_000_000  # USD nanodollars


class Journal:
    """A single writer. An interrupt leaves an outstanding reservation and blocks restart."""

    def __init__(self, path: Path):
        self.path = path
        self.used = 0
        self.file = path.open("xb")

    def append(self, event: str, **fields) -> None:
        self.file.write(encode(dict(event=event, **fields)) + b"\n")
        self.file.flush()
        os.fsync(self.file.fileno())

    def reserve(
        self, model: str, index: int, turn: int, wire: bytes, amount: int
    ) -> None:
        require(0 < amount <= CAP - self.used, "Insufficient hosted allowance")
        self.append(
            "reserve",
            model=model,
            index=index,
            turn=turn,
            request_sha256=sha256(wire).hexdigest(),
            reserved_nano=amount,
        )
        self.used += amount

    def settle(self, call: dict) -> None:
        self.append("settle", **call)
        amount = call["nano"]
        require(0 <= amount <= call["reserved_nano"], "Price exceeded reservation")
        self.used += amount - call["reserved_nano"]

    def close(self) -> None:
        self.file.close()


class Expired(Exception):
    """Monotonic request alarm, separate from an earlier TLS or socket failure."""


def _expire(_signum, _frame):
    raise Expired


@contextmanager
def limit(seconds: float):
    # HTTPS socket timeouts alone do not bound a slow, incremental response.
    require(not any(signal.getitimer(signal.ITIMER_REAL)), "Timer in use")
    previous = signal.signal(signal.SIGALRM, _expire)
    try:
        if seconds <= 0:
            raise Expired
        signal.setitimer(signal.ITIMER_REAL, seconds)
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def request(
    model: str, wire: bytes, key: str, reserved: int, until: int
) -> tuple[dict, str]:
    """Keep only normalized usage and digests. Never log HTTP exceptions."""
    start = monotonic_ns()
    call = dict(
        request_sha256=sha256(wire).hexdigest(),
        response_sha256=None,
        status=None,
        result="error",
        input_tokens=0,
        output_tokens=0,
        nano=reserved,
        reserved_nano=reserved,
        written_tokens=0,
        cached_tokens=0,
        final_byte_ns=None,
    )
    text = ""
    seconds = (until - start) / 1e9
    try:
        with limit(seconds):
            try:
                code, raw = api._post(model, wire, key, seconds)
            except Expired:
                raise
            except Exception:
                # Some exceptions contain headers. The full reservation remains.
                return call, text
            received = monotonic_ns()
    except Expired:
        call["result"] = "timeout"
    else:
        call.update(
            status=code, final_byte_ns=received, response_sha256=sha256(raw).hexdigest()
        )
        result = api._settle(model, key, code, raw, reserved, len(wire) + api.OVERHEAD)
        text = result.pop("text")
        call["result"] = result.pop("status")
        call.update(result)
        if model.startswith("claude-") and call["input_tokens"]:
            usage = json.loads(raw, object_pairs_hook=api._unique)["usage"]
            call["written_tokens"] = usage.get("cache_creation_input_tokens", 0)
            call["cached_tokens"] = usage.get("cache_read_input_tokens", 0)
    finally:
        call["elapsed_ns"] = monotonic_ns() - start
    return call, text


def job(journal: Journal, model: str, index: int, key: str) -> dict:
    require(
        model in ORDER and type(index) is int and 0 <= index < 24, "Invalid assignment"
    )
    require(
        type(key) is str
        and 4 <= len(key) <= 4096
        and key.isascii()
        and key.isprintable()
        and " " not in key
        and key.startswith("sk-")
        and key.startswith("sk-ant-") == model.startswith("claude-"),
        "Invalid credential",
    )
    rows = schedule()
    require(digest(rows) == SCHEDULE, "Schedule changed")
    source, display, seconds, wording, fmt = params(rows[index])
    calls = []
    with Receiver(source, display, seconds, wording, fmt) as host:
        # Arm the network bound just before dispatch. Only the receiver commits.
        until = monotonic_ns() + seconds * 10**9
        message = host.dispatch()
        for i in range(2):
            if message is None:
                break
            prompt = encode(message).decode()
            require(key not in prompt, "Unsafe input")
            wire, held = api._request(model, prompt)
            journal.reserve(model, index, i, wire, held)
            call, text = request(model, wire, key, held, until)
            calls.append(call)
            if call["result"] == "timeout":
                require(host.cancelled.wait(2), "Missing timeout signal")
                break
            if call["status"] != 200 or not call["input_tokens"]:
                host.fail(i)
                break
            message = host.reply(i, text if call["result"] == "ok" else "invalid")
            if message is not None:
                journal.settle(call)
        result = host.result()
        wall = monotonic_ns() - result["dispatch_ns"]
    journal.settle(calls[-1])
    for call in calls:
        if call["final_byte_ns"] is not None:
            call["final_byte_ns"] -= result["dispatch_ns"]
    decision = result["decision"]
    if decision == "timeout":
        elapsed = seconds * 10**9
    elif decision == "transport":
        elapsed = result["transport_ns"]
    else:
        elapsed = result["turns"][-1]["commit_ns"]
    _sanitize(result, source, display, seconds, wording, fmt)
    return dict(
        model=model,
        index=index,
        calls=calls,
        elapsed_ns=elapsed,
        wall_ns=wall,
        **result,
    )


def run(folder: Path) -> None:
    from live import credential

    require(
        not folder.resolve().is_relative_to(ROOT.parents[1]),
        "Use private output outside this repository",
    )
    require(
        set(ORDER) == set(api.MODELS)
        and api.MAX_OUTPUT == 1024
        and digest(schedule()) == SCHEDULE,
        "Unapproved settings",
    )
    keys = {model: credential(model) for model in ORDER}
    folder.mkdir(mode=0o700)
    journal = Journal(folder / "charges.jsonl")
    records = []
    errors = 0
    try:
        with (folder / "events.jsonl").open("xb") as events:
            for model in ORDER:
                for index in range(24):
                    events.write(
                        encode(dict(assigned=model, index=index, schedule=SCHEDULE))
                        + b"\n"
                    )
                    events.flush()
                    os.fsync(events.fileno())
                    record = job(journal, model, index, keys[model])
                    events.write(encode(record) + b"\n")
                    events.flush()
                    os.fsync(events.fileno())
                    records.append(record)
                    errors = errors + 1 if record["transport_ns"] is not None else 0
                    print(
                        model,
                        index + 1,
                        "saved",
                        errors,
                        "consecutive faults",
                        flush=True,
                    )
                    require(errors < 3, "Three consecutive infrastructure faults")
                    require(
                        record["calls"][-1]["status"] not in (401, 402, 403),
                        "Access lost",
                    )
    finally:
        journal.close()
    require(
        journal.used == sum(c["nano"] for r in records for c in r["calls"]),
        "Unsettled spend",
    )
    data = dict(
        scope="public-hosted-qa-only",
        schedule_sha256=SCHEDULE,
        cap_nano=CAP,
        records=records,
    )
    with (folder / "hosted.json").open("xb") as output:
        output.write(encode(data) + b"\n")
    print("complete", len(records), "estimated nanodollars", journal.used, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-hosted", type=Path, required=True, metavar="FRESH_PRIVATE_FOLDER"
    )
    args = parser.parse_args()
    os.umask(0o077)
    try:
        run(args.run_hosted)
    except Exception as error:
        raise SystemExit(
            f"Hosted QA stopped ({type(error).__name__}). Inspect private journal. No automatic retry."
        ) from None

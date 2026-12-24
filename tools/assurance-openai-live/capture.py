"""Ask OpenAI for one stage of one part. Needs ``--live-openai``, a key and the shared ledger.

``capture.py MODEL PART STAGE FOLDER --live-openai`` appends one JSON line for each answer. A
stopped run asks only for the rows that are missing. Response identifiers are never saved.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import parts

PRIOR = parts.TOOLS / "assurance-continuity"
sys.path.insert(0, str(PRIOR))
try:
    import openai_transport
finally:
    sys.path.remove(str(PRIOR))

Transport = openai_transport.Transport
TransportError = openai_transport.TransportError
BudgetError = openai_transport.BudgetError

# USD for a million tokens in and out: the listed price, with the input side raised to the
# cache-write rate so that the ledger never counts too little.
RATES = {
    "gpt-6-luna": (0.125, 0.5),
    "gpt-6.1-terra": (1.25, 5),
    "gpt-6.2-sol": (2.5, 10),
}
CAP_USD = 25
AT_ONCE = 6
ATTEMPTS = 4
WAITS = (2, 10, 30)
# The provider sent no answer. Anything else stops the run.
AGAIN = re.compile(r"http_(408|409|429|5\d\d)|transport_error")
INSTRUMENT = (
    "tools/assurance-openai-live/parts.py",
    "tools/assurance-openai-live/capture.py",
    "tools/assurance-continuity/openai_transport.py",
    "tools/assurance-origin/study.py",
    "tools/assurance-origin/register.py",
    "tools/assurance-custody/study.py",
    "tools/assurance-custody/custody.py",
    "tools/assurance-origin-live/study.py",
    "tools/assurance-origin-live/tasks.py",
)


class Stopped(RuntimeError):
    """The capture cannot go on. Rows already saved are kept."""


def nano_rates() -> dict:
    return dict(RATES)


def instrument() -> dict[str, str]:
    root = parts.TOOLS.parent
    return {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in INSTRUMENT}


def path(out: Path, kind: str, model: str, part: str, stage: str) -> Path:
    return out / f"{part}.{stage}.{model}.{kind}.jsonl"


def load(out: Path, kind: str, model: str, part: str, stage: str) -> list[dict]:
    file = path(out, kind, model, part, stage)
    return (
        [json.loads(x) for x in file.read_text().splitlines()] if file.exists() else []
    )


def served_by(requested: str, served: object) -> bool:
    return type(served) is str and (
        served == requested
        or re.fullmatch(re.escape(requested) + r"-\d{4}-\d{2}-\d{2}", served)
        is not None
    )


def answer(body: dict, raw: dict) -> dict:
    """What is kept from one response. Nothing in it identifies the account or the request."""
    if not served_by(body["model"], raw.get("model")):
        raise Stopped("another model answered")
    items = [x for x in raw.get("output") or [] if x.get("type") != "reasoning"]
    calls = [x for x in items if x.get("type") == "function_call"]
    text = "".join(
        piece.get("text") or piece.get("refusal") or ""
        for x in items
        if x.get("type") == "message"
        for piece in x.get("content") or []
    )
    name = body["tools"][0]["name"] if "tools" in body else None
    called = len(items) == 1 and len(calls) == 1 and calls[0].get("name") == name
    usage = raw["usage"]
    details = usage.get("output_tokens_details") or {}
    return dict(
        raw=calls[0]["arguments"] if called else text,
        called=called,
        truncated=raw.get("status") != "completed",
        served=raw["model"],
        tokens=dict(
            input=usage["input_tokens"],
            output=usage["output_tokens"],
            reasoning=details.get("reasoning_tokens"),
        ),
    )


def ask(send, body: dict, failed, wait) -> dict:
    """One answer. Asks again only when the provider sent none."""
    for attempt in range(ATTEMPTS):
        try:
            raw = send(body)
        except BudgetError:
            raise Stopped("the spending cap is reached") from None
        except TransportError as exc:
            status = str(exc).split()[-1]
            if not AGAIN.fullmatch(status):
                raise Stopped(f"the request ended with {status}") from None
            failed(status)
            if attempt < len(WAITS):
                wait(WAITS[attempt])
        else:
            return answer(body, raw)
    raise Stopped("four attempts brought no answer")


def require_qualified(out: Path, model: str) -> None:
    rows = sorted(
        load(out, "rows", model, "24", "qualification"), key=lambda r: r["index"]
    )
    try:
        parts.check("24", "qualification", rows)
    except ValueError:
        raise Stopped("no finished qualification") from None
    if not parts.P24.eligibility(parts.rows24(rows))["eligible"]:
        raise Stopped("the model did not qualify")


def fill(out: Path, model: str, part: str, stage: str, send, wait=time.sleep) -> dict:
    if (part, stage) == ("24", "main"):
        require_qualified(out, model)
    rows = parts.schedule(part, stage)
    done = {r["index"]: r for r in load(out, "rows", model, part, stage)}
    note = dict(
        started=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        had=len(done),
        instrument=instrument(),
    )
    for before in load(out, "runs", model, part, stage):
        if before["instrument"] != note["instrument"]:
            raise Stopped("the instrument changed during this capture")
    lock, halt = threading.Lock(), threading.Event()

    def save(kind: str, value: dict) -> None:
        with lock, path(out, kind, model, part, stage).open("a") as sink:
            sink.write(json.dumps(value, sort_keys=True) + "\n")
            sink.flush()
            os.fsync(sink.fileno())

    def run(block: list[dict]) -> None:
        try:
            for row in block:
                if halt.is_set():
                    return
                if row["index"] in done:
                    continue
                body = parts.body(model, row, done)

                def failed(status: str, index: int = row["index"]) -> None:
                    save("failed", dict(index=index, status=status))

                got = ask(send, body, failed, wait)
                got = dict(row, messages=body["input"], **got)
                save("rows", got)
                done[row["index"]] = got
        except BaseException:
            halt.set()
            raise

    if len(done) < len(rows):
        save("runs", note)
    blocks: dict = {}
    for row in rows:
        blocks.setdefault(parts.block(part, row), []).append(row)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for job in [pool.submit(run, b) for b in blocks.values()]:
            job.result()
    return dict(model=model, part=part, stage=stage, rows=len(done))


def read_key() -> str:
    file = Path.home() / ".config/simurgh/keys.env"
    with os.fdopen(os.open(file, os.O_RDONLY | os.O_NOFOLLOW)) as stream:
        facts = os.fstat(stream.fileno())
        if facts.st_uid != os.getuid() or stat.S_IMODE(facts.st_mode) & 0o077:
            raise Stopped("the key file is open to others")
        found = re.findall(
            r"""^(?:export )?OPENAI_API_KEY=["']?([^"'\s]+)""", stream.read(), re.M
        )
    if len(found) != 1:
        raise Stopped("one key is needed")
    return found[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=parts.MODELS)
    parser.add_argument("part", choices=parts.PARTS)
    parser.add_argument("stage")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--live-openai", action="store_true", required=True)
    args = parser.parse_args()
    if stat.S_IMODE(args.folder.stat().st_mode) & 0o077:
        raise SystemExit("the folder must be private")
    os.environ["OPENAI_API_KEY"] = read_key()
    send = Transport(args.folder, RATES, cap_usd=CAP_USD, timeout=120)
    try:
        print(json.dumps(fill(args.folder, args.model, args.part, args.stage, send)))
    except Stopped as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 1
    finally:
        spent = send.summary()
        print(json.dumps({k: spent[k] for k in ("counts", "committed_usd", "cap_usd")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

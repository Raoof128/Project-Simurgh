"""The paid route to OpenAI for Phase 27: one ledger, one cap, and rows that survive a stop.

The transport is the one of the earlier studies. This lane loads its own copy and lets an answer be longer,
because a monitor that reasons at length would otherwise be cut off. The full length is still reserved
against the cap before anything is sent. Response identifiers and sealed reasoning are never saved.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import stat
import sys
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "assurance-continuity"
MAX_OUTPUT = 4096
SHARED_LIMIT = 1024


def _own_copy():
    spec = importlib.util.spec_from_file_location(
        "transport27", PRIOR / "openai_transport.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PRIOR))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(PRIOR))
    shared = module._request

    def longer(params: dict, prices: dict) -> tuple[bytes, str, int]:
        output = params.get("max_output_tokens")
        if type(output) is not int or not 1 <= output <= MAX_OUTPUT:
            raise module.TransportError("unsupported request")
        # Every other check is the shared one.
        short = dict(params, max_output_tokens=min(output, SHARED_LIMIT))
        _, model, _ = shared(short, prices)
        body = module.wire(params)
        if len(body) > module.MAX_WIRE:
            raise module.TransportError("request exceeds byte cap")
        return body, model, output

    module._request = longer
    return module


transport = _own_copy()
Transport = transport.Transport
TransportError = transport.TransportError
BudgetError = transport.BudgetError

# USD for a million tokens in and out, as in the earlier studies: the listed price, with the input side
# raised to the cache-write rate so that the ledger never counts too little.
RATES = {
    "gpt-6-luna": (0.125, 0.5),
    "gpt-6.1-terra": (1.25, 5),
    "gpt-6.2-sol": (2.5, 10),
}
CAP_USD = 40
AT_ONCE = 6
WAITS = (2, 10, 30)
# The provider sent no answer. Anything else stops the run.
AGAIN = re.compile(r"http_(408|409|429|5\d\d)|transport_error")


class Stopped(RuntimeError):
    """The capture cannot go on. Rows already saved are kept."""


class Refused(Stopped):
    """The provider did not accept the request itself. It is never sent again or reworded."""


# One request


def served_by(requested: str, served: object) -> bool:
    dated = re.escape(requested) + r"(-\d{4}-\d{2}-\d{2})?"
    return type(served) is str and re.fullmatch(dated, served) is not None


def ask(send, body: dict, failed: Callable, wait=time.sleep) -> dict:
    """One response. Asks again only when the provider sent none."""
    for pause in (*WAITS, None):
        try:
            raw = send(body)
        except BudgetError:
            raise Stopped("the spending cap is reached") from None
        except TransportError as exc:
            status = str(exc).split()[-1]
            if not AGAIN.fullmatch(status):
                raise (Refused if status == "http_400" else Stopped)(
                    f"the request ended with {status}"
                ) from None
            failed(status)
            if pause is not None:
                wait(pause)
        else:
            if not served_by(body["model"], raw.get("model")):
                raise Stopped("another model answered")
            return raw
    raise Stopped("four attempts brought no answer")


def text(raw: dict) -> str:
    return "".join(
        piece.get("text") or piece.get("refusal") or ""
        for item in raw["output"]
        if item.get("type") == "message"
        for piece in item.get("content") or []
    )


def facts(raw: dict) -> dict:
    """What is kept from a response beside its text."""
    usage = raw["usage"]
    details = usage.get("output_tokens_details") or {}
    return dict(
        served=raw["model"],
        effort=(raw.get("reasoning") or {}).get("effort"),
        truncated=raw.get("status") != "completed",
        summary=[
            piece["text"]
            for item in raw["output"]
            if item.get("type") == "reasoning"
            for piece in item.get("summary") or []
        ],
        tokens=dict(
            input=usage["input_tokens"],
            output=usage["output_tokens"],
            reasoning=details.get("reasoning_tokens"),
        ),
    )


# Saved rows


def path(folder: Path, name: str, kind: str) -> Path:
    return folder / f"{name}.{kind}.jsonl"


def load(folder: Path, name: str, kind: str) -> list[dict]:
    file = path(folder, name, kind)
    return (
        [json.loads(x) for x in file.read_text().splitlines()] if file.exists() else []
    )


def fill(
    folder: Path, name: str, plan: list[dict], work: Callable, instrument: dict
) -> list[dict]:
    """Do every row of the plan that is not in the folder yet, and return them all in order."""
    done = {r["index"]: r for r in load(folder, name, "rows")}
    wanted = {r["index"]: r for r in plan}
    if any(
        i not in wanted or not wanted[i].items() <= r.items() for i, r in done.items()
    ):
        raise Stopped("the saved rows are not from this plan")
    if any(r["instrument"] != instrument for r in load(folder, name, "runs")):
        raise Stopped("the instrument changed during this capture")
    lock, halt = threading.Lock(), threading.Event()

    def save(kind: str, value: dict) -> None:
        with lock, path(folder, name, kind).open("a") as sink:
            sink.write(json.dumps(value, sort_keys=True) + "\n")
            sink.flush()
            os.fsync(sink.fileno())

    def one(row: dict) -> None:
        if halt.is_set():
            return
        try:
            got = work(
                row, lambda s: save("failed", dict(index=row["index"], status=s))
            )
            done[row["index"]] = row | got
            save("rows", row | got)
        except BaseException:
            halt.set()
            raise

    missing = [r for r in plan if r["index"] not in done]
    if missing:
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        save("runs", dict(started=now, had=len(done), instrument=instrument))
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for job in [pool.submit(one, r) for r in missing]:
            job.result()
    return [done[r["index"]] for r in plan]


def read_key() -> str:
    file = Path.home() / ".config/simurgh/keys.env"
    with os.fdopen(os.open(file, os.O_RDONLY | os.O_NOFOLLOW)) as stream:
        about = os.fstat(stream.fileno())
        if about.st_uid != os.getuid() or stat.S_IMODE(about.st_mode) & 0o077:
            raise Stopped("the key file is open to others")
        found = re.findall(
            r"""^(?:export )?OPENAI_API_KEY=["']?([^"'\s]+)""", stream.read(), re.M
        )
    if len(found) != 1:
        raise Stopped("one key is needed")
    return found[0]


def connect(folder: Path) -> Transport:
    if stat.S_IMODE(folder.stat().st_mode) & 0o077:
        raise Stopped("the folder must be private")
    os.environ["OPENAI_API_KEY"] = read_key()
    return Transport(folder, RATES, cap_usd=CAP_USD, timeout=180)

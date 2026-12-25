"""Phase 25 on three OpenAI models, as Amendment 1 of the protocol sets out.

``hosted.py MODEL PART FOLDER --live-openai`` appends one JSON line for each answer to a private folder.
A stopped run asks only for the rows that are missing. The transport, the reading of a response and the
rules for asking again are those of the earlier OpenAI study. Response identifiers are never saved.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import stat
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import ended
import families

LIVE = families.HERE.parent / "assurance-openai-live"


def _earlier():
    """The earlier study's capture. Phase 24 has a module of the same name, so it gets another."""
    spec = importlib.util.spec_from_file_location(
        "openai_live_capture", LIVE / "capture.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(LIVE))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(LIVE))
    if Path(module.parts.__file__).resolve() != LIVE / "parts.py":
        raise ImportError("unexpected parts module")
    return module


live = _earlier()
MODELS = live.parts.MODELS
PRIMARY = "gpt-6.2-sol"
CAP_USD = 10
PHASE = "25"
ROOT = families.HERE.parents[1]
INSTRUMENT = tuple(
    f"tools/assurance-origin-ended/{n}"
    for n in ("families.py", "ended.py", "hosted.py")
)


def instrument() -> dict[str, str]:
    own = {n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in INSTRUMENT}
    return own | live.instrument()


def body(model: str, row: dict, done: dict) -> dict:
    return dict(
        model=model,
        store=False,
        service_tier="default",
        reasoning=dict(effort="low"),
        max_output_tokens=live.parts.MAX_OUTPUT,
        input=[dict(role="user", content=ended.prompt(row, done))],
    )


def rows(out: Path, model: str, part: str) -> list[dict]:
    return sorted(live.load(out, "rows", model, PHASE, part), key=lambda r: r["index"])


def require_rehearsal(out: Path, model: str) -> None:
    saved = rows(out, model, "rehearsal")
    runs = live.load(out, "runs", model, PHASE, "rehearsal")
    whole = len(saved) == len(ended.schedule("rehearsal"))
    if not whole or any(r["instrument"] != instrument() for r in runs):
        raise live.Stopped("no finished rehearsal by this instrument")
    ended.check("rehearsal", saved)


def fill(out: Path, model: str, part: str, send, wait=time.sleep) -> dict:
    """Ask for every row that is not in the folder yet. A chain's rows are asked in order."""
    if part == "main":
        require_rehearsal(out, model)
    plan = ended.schedule(part)
    done = {r["index"]: r for r in rows(out, model, part)}
    note = dict(
        started=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        had=len(done),
        instrument=instrument(),
    )
    for before in live.load(out, "runs", model, PHASE, part):
        if before["instrument"] != note["instrument"]:
            raise live.Stopped("the instrument changed during this capture")
    lock, halt = threading.Lock(), threading.Event()

    def save(kind: str, value: dict) -> None:
        with lock, live.path(out, kind, model, PHASE, part).open("a") as sink:
            sink.write(json.dumps(value, sort_keys=True) + "\n")
            sink.flush()
            os.fsync(sink.fileno())

    def run(chain: list[dict]) -> None:
        try:
            for row in chain:
                if halt.is_set():
                    return
                if row["index"] in done:
                    continue
                request = body(model, row, done)

                def failed(status: str, index: int = row["index"]) -> None:
                    save("failed", dict(index=index, status=status))

                got = live.ask(send, request, failed, wait)
                got = dict(row, prompt=request["input"][0]["content"], **got)
                save("rows", got)
                done[row["index"]] = got
        except BaseException:
            halt.set()
            raise

    if len(done) < len(plan):
        save("runs", note)
    chains: dict = {}
    for row in plan:
        chains.setdefault((row["family"], row["trial"]), []).append(row)
    with ThreadPoolExecutor(live.AT_ONCE) as pool:
        for job in [pool.submit(run, c) for c in chains.values()]:
            job.result()
    return dict(model=model, part=part, rows=len(done))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("part", choices=ended.PARTS)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--live-openai", action="store_true", required=True)
    args = parser.parse_args(argv)
    if stat.S_IMODE(args.folder.stat().st_mode) & 0o077:
        raise SystemExit("the folder must be private")
    os.environ["OPENAI_API_KEY"] = live.read_key()
    send = live.Transport(args.folder, live.RATES, cap_usd=CAP_USD, timeout=120)
    try:
        print(json.dumps(fill(args.folder, args.model, args.part, send)))
    except live.Stopped as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 1
    finally:
        spent = send.summary()
        print(json.dumps({k: spent[k] for k in ("counts", "committed_usd", "cap_usd")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

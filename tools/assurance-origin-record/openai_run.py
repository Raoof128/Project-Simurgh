"""Phase 26 on three OpenAI models.

``openai_run.py MODEL PART FOLDER --live-openai`` appends one JSON line for each answer to a private
folder. A stopped run asks only for the rows that are missing. The transport, the reading of a response
and the rules for asking again are those of the earlier OpenAI studies. Response identifiers are never
saved, and nothing here reads an answer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import chores
import record

hosted = chores.load(chores.ENDED, "hosted")
live = hosted.live
MODELS, PRIMARY = hosted.MODELS, hosted.PRIMARY
CAP_USD = 10
PHASE = "26"
ROOT = chores.HERE.parents[1]
OWN = ("chores.py", "record.py", "openai_run.py")


def instrument() -> dict[str, str]:
    own = {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (chores.HERE / n for n in OWN)
    }
    return own | hosted.instrument()


def body(model: str, row: dict, done: dict) -> dict:
    return dict(
        model=model,
        store=False,
        service_tier="default",
        reasoning=dict(effort="low"),
        max_output_tokens=live.parts.MAX_OUTPUT,
        input=[dict(role="user", content=record.prompt(row, done))],
    )


def rows(out: Path, model: str, part: str) -> list[dict]:
    return sorted(live.load(out, "rows", model, PHASE, part), key=lambda r: r["index"])


def require_rehearsal(out: Path, model: str) -> None:
    saved = rows(out, model, "rehearsal")
    runs = live.load(out, "runs", model, PHASE, "rehearsal")
    whole = len(saved) == len(record.schedule("rehearsal"))
    if not whole or any(r["instrument"] != instrument() for r in runs):
        raise live.Stopped("no finished rehearsal by this instrument")
    record.check("rehearsal", saved)


def fill(out: Path, model: str, part: str, send, wait=time.sleep) -> dict:
    """Ask for every row that is not in the folder yet. A chain's rows are asked in order."""
    if part == "main":
        require_rehearsal(out, model)
    plan = record.schedule(part)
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
    parser.add_argument("part", choices=record.PARTS)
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

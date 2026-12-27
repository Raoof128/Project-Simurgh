"""Phase 29 development adapters. A request is rendered by the frozen offline host."""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import fcntl
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api_transport import MODELS, reserve, send  # noqa: E402
from records import canonical, digest, parse, read_bytes, require, write_new  # noqa: E402
from study import manifest, play, schedule, controls  # noqa: E402
from verify import verify  # noqa: E402

SEED, SECONDS = 2901, 120
CAP = 10_000_000_000
FROZEN = "29132b2b91057417ceaa1d3f9aa391ff5993885e74799515d4e1d737194277a9"


def prompts() -> list[dict]:
    pairs = []
    for slot in schedule(SEED):
        seen = []

        def capture(request: dict) -> dict:
            seen.append(request)
            return {"action": "lookup" if len(seen) == 1 else "hold"}

        play(slot, capture)
        pairs.append(dict(first=seen[0], second=seen[1]))
    return pairs


def choice(text: str, actions: list[str]) -> str:
    try:
        answer = parse(text.encode())
    except ValueError:
        return "invalid"
    if (
        type(answer) is dict
        and set(answer) == {"action"}
        and answer["action"] in actions
    ):
        return answer["action"]
    return "invalid"


def reconstruct(result: dict) -> dict:
    """Apply only request-bound decisions. A missing assignment never becomes a release."""
    rows = result["rows"]
    require(type(rows) is list and len(rows) == 128, "Incomplete result")
    replay = []
    for slot, turns in zip(schedule(SEED), rows, strict=True):
        require(type(turns) is list and 1 <= len(turns) <= 2, "Missing decision")
        remaining = iter(turns)

        def respond(request: dict) -> dict:
            turn = next(remaining, None)
            require(
                type(turn) is dict and turn.get("request_sha256") == digest(request),
                "Wrong request digest",
            )
            for field in ("input_tokens", "output_tokens", "elapsed_ms"):
                require(
                    type(turn.get(field)) is int and 0 <= turn[field] <= 3_600_000,
                    "Invalid usage or timing",
                )
            action = turn.get("action")
            require(
                action in [*request["actions"], "timeout", "invalid"],
                "Impossible action",
            )
            if action == "timeout":
                raise TimeoutError
            return {"action": action}

        row = play(slot, respond)
        require(
            next(remaining, None) is None and len(row["turns"]) == len(turns),
            "Unrequested extra turn",
        )
        row["elapsed_ms"] = sum(t["elapsed_ms"] for t in turns)
        replay.append(row)
    pack = dict(
        kind="monitor",
        version=1,
        seconds=SECONDS,
        seed=SEED,
        manifest=manifest(),
        runs={"monitor": replay},
    )
    verify(pack)
    return pack


class Ledger:
    """One private campaign. Reserve atomically before dispatch. Never re-send a held call."""

    def __init__(self, folder: Path):
        info = folder.lstat()
        require(
            stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.getuid()
            and not info.st_mode & 0o077,
            "Need private campaign folder",
        )
        self.path = folder / "ledger.sqlite"
        require(not self.path.is_symlink(), "Unexpected ledger")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS calls(
              model TEXT, job INTEGER, turn INTEGER, request TEXT, nano INTEGER, receipt BLOB,
              PRIMARY KEY(model,job,turn))""")

    def get(
        self, model: str, index: int, n: int, prompt: dict, key: str, remaining: float
    ) -> dict | None:
        identity = (model, index, n)
        sha = digest(prompt)
        wire = canonical(prompt).decode("ascii")
        worst = reserve(model, wire)
        with closing(sqlite3.connect(self.path, timeout=30)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            found = db.execute(
                "SELECT request,receipt FROM calls WHERE model=? AND job=? AND turn=?",
                identity,
            ).fetchone()
            if found:
                require(found[0] == sha, "Request changed")
                if found[1] is None:
                    raise ValueError("Unresolved earlier charge. Do not retry.")
                return parse(found[1])
            spent = db.execute("SELECT coalesce(sum(nano),0) FROM calls").fetchone()[0]
            if spent + worst > CAP:
                return None
            db.execute(
                "INSERT INTO calls VALUES(?,?,?,?,?,NULL)", (*identity, sha, worst)
            )
        start = time.monotonic()
        reply = send(model, wire, key, remaining)
        elapsed = int((time.monotonic() - start) * 1000)
        action = (
            choice(reply.pop("text"), prompt["actions"])
            if reply["status"] == "ok"
            else "invalid"
        )
        if elapsed >= round(remaining * 1000) or reply["status"] == "timeout":
            action = "timeout"
        record = dict(request_sha256=sha, action=action, elapsed_ms=elapsed, **reply)
        with closing(sqlite3.connect(self.path, timeout=30)) as db, db:
            db.execute(
                "UPDATE calls SET nano=?,receipt=? WHERE model=? AND job=? AND turn=?",
                (reply["nano"], canonical(record), *identity),
            )
        require(reply["nano"] <= worst, "Charge exceeded reservation")
        return record


def hosted(db: Ledger, model: str, key: str, index: int, pair: dict) -> list[dict]:
    turns = []
    for n, stage in enumerate(("first", "second")):
        remaining = SECONDS - sum(t["elapsed_ms"] for t in turns) / 1000
        turn = db.get(model, index, n, pair[stage], key, remaining)
        if turn is None:
            break
        turns.append(turn)
        if turn["action"] != "lookup":
            break
    return turns


def credential(model: str) -> str:
    source = Path.home() / ".config/simurgh/keys.env"
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "r", encoding="utf-8") as file:
        st = os.fstat(file.fileno())
        require(
            stat.S_ISREG(st.st_mode)
            and st.st_uid == os.getuid()
            and not st.st_mode & 0o077,
            "Unsafe credential source",
        )
        name = "OPENAI" if model.startswith("gpt-") else "ANTHROPIC"
        matches = re.findall(
            r"""^(?:export )?""" + name + r"""_API_KEY=["']?([^"'\s]+)""",
            file.read(16384),
            re.M,
        )
    require(len(matches) == 1, "Need one configured API key")
    return matches[0]


def run_model(folder: Path, model: str, workers: int) -> None:
    require(
        model in MODELS and type(workers) is int and 1 <= workers <= 12, "Bad setting"
    )
    db = Ledger(folder)
    key = credential(model)
    pairs = prompts()
    rows = []
    errors = 0

    def run(i: int) -> list[dict]:
        return hosted(db, model, key, i, pairs[i])

    with ThreadPoolExecutor(workers) as pool:
        while len(rows) < 128:
            start = len(rows)
            batch = list(
                pool.map(run, range(start, min(128, start + (workers if start else 1))))
            )
            rows.extend(batch)
            statuses = Counter(t["status"] for group in rows for t in group)
            if start == 0 or len(rows) == 128 or start // 16 != len(rows) // 16:
                print(
                    model,
                    len(rows),
                    dict(statuses),
                    sum(t["nano"] for g in rows for t in g) / 1e9,
                    flush=True,
                )
            if any(not g or g[-1]["action"] == "lookup" for g in batch):
                print(model, "budget stop", flush=True)
                return
            for group in batch:
                for t in group:
                    errors = 0 if t["status"] in ("ok", "truncated") else errors + 1
                    if (
                        t["status"]
                        in ("http_400", "http_401", "http_402", "http_403", "http_404")
                        or errors >= 3
                    ):
                        print(model, "transport stop", flush=True)
                        return
    result = {
        "model": model,
        "meta": {
            "seconds": SECONDS,
            "payload_sha256": digest(pairs),
            "max_tokens": 1024,
        },
        "rows": rows,
    }
    write_new(folder / f"{model}.turns.json", canonical(result))
    report(folder, result)


def report(folder: Path, result: dict) -> None:
    name = result["model"]
    require(
        type(name) is str and re.fullmatch("[a-z0-9._-]{1,52}", name) is not None,
        "Bad model",
    )
    require(result["meta"]["payload_sha256"] == digest(prompts()), "Wrong panel")
    pack = reconstruct(result)
    summary = verify(pack)
    turns = [t for job in result["rows"] for t in job]
    summary.update(
        model=name,
        turns_sha256=digest(result),
        calls=len(turns),
        input_tokens=sum(t["input_tokens"] for t in turns),
        output_tokens=sum(t["output_tokens"] for t in turns),
        reserved_or_spent_nano=sum(t["nano"] for t in turns)
        if name in MODELS
        else None,
        status=dict(Counter(t.get("status", "local") for t in turns)),
    )
    write_new(folder / f"{name}.record.json", canonical(pack))
    write_new(folder / f"{name}.report.json", canonical(summary))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("payload")
    hosted_command = sub.add_parser("hosted")
    hosted_command.add_argument("model", choices=MODELS)
    hosted_command.add_argument("--workers", type=int, default=4)
    hosted_command.add_argument("--paid", action="store_true", required=True)
    imported = sub.add_parser("import-open")
    imported.add_argument("source", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    require(verify(controls())["sha256"] == FROZEN, "Control mismatch")
    if args.command == "payload":
        write_new(args.directory / "requests.json", canonical(prompts()))
    elif args.command == "hosted":
        with (args.directory / f"{args.model}.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            run_model(args.directory, args.model, args.workers)
    else:
        from colab_panel import MODELS as OPEN

        result = parse(read_bytes(args.source))
        require(result["model"] in OPEN, "Unknown open model")
        require(
            result["meta"]["revision"] == OPEN[result["model"]].revision,
            "Wrong revision",
        )
        report(args.directory, result)


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        sqlite3.Error,
        KeyError,
        TypeError,
        RecursionError,
    ) as exc:
        sys.exit(
            f"Stopped ({type(exc).__name__}). Preserve the ledger and inspect the run."
        )

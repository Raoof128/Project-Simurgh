"""The paid route to Claude for Phase 28: one ledger, one stop, prompt caching and tools.

Rules of the Messages API that shape this file, read on 26 December 2026:
- system, tools and earlier messages may not change while thinking blocks are sent back, so a request for a summary
  keeps the tools and sets ``tool_choice`` to none, and an answer goes back exactly as it came;
- these models take no sampling parameters;
- the cache holds a prefix for five minutes and is priced apart from other input.
The ledger holds amounts only. No prompt, answer, identifier or key is written to it.
"""

from __future__ import annotations

import http.client
import json
import os
import re
import sqlite3
import ssl
import stat
import time
from contextlib import closing
from pathlib import Path

CAP_USD = 90
NANO = 1_000_000_000
MAX_OUTPUT = 8192
VERSION = "2026-10-21"
WAITS = (2, 10, 30, 60)
AGAIN = {408, 409, 429, 500, 502, 503, 504, 529}
# USD for a million tokens: input, five-minute cache write, cache read, output.
RATES = {
    "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),
    "claude-sonnet-5-6": (2, 2.5, 0.10, 10),
    "claude-opus-5-6": (4, 5, 0.20, 20),
}
# Haiku 5.5 costs five times as much when the prompt is longer than this.
LONG, LONGER = 100_000, 5
PARTS = (
    "input_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
    "output_tokens",
)


class Stopped(RuntimeError):
    """The run cannot go on. Rows already saved are kept."""


def cost(model: str, usage: dict) -> int:
    """Billionths of a dollar."""
    counts = [usage.get(p, 0) for p in PARTS]
    if any(type(n) is not int or n < 0 for n in counts):
        raise ValueError("no usable count of tokens")
    times = LONGER if model == "claude-haiku-5-5" and sum(counts[:3]) > LONG else 1
    return round(
        times
        * sum(n * rate * 1000 for n, rate in zip(counts, RATES[model], strict=True))
    )


class Ledger:
    def __init__(self, folder: Path, cap: float = CAP_USD, until: float = CAP_USD):
        """``until`` is an earlier stop for one part of the study, counted on the same ledger."""
        if not 0 < cap <= CAP_USD or not 0 < until <= CAP_USD:
            raise ValueError("the stop cannot be raised")
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        if stat.S_IMODE(folder.stat().st_mode) & 0o077:
            raise Stopped("the ledger folder is open to others")
        self.file = folder / "claude.sqlite"
        with closing(self._db()) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS policy(id INTEGER PRIMARY KEY CHECK(id=1), cap INTEGER)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, model TEXT, nano INTEGER, status TEXT, "
                "input INTEGER, written INTEGER, read INTEGER, output INTEGER, at INTEGER)"
            )
            db.execute("INSERT OR IGNORE INTO policy VALUES(1,?)", (round(cap * NANO),))
            held = db.execute("SELECT cap FROM policy").fetchone()[0]
        if held != round(cap * NANO):
            raise Stopped("this ledger was opened with another stop")
        self.stop = min(held, round(until * NANO))

    def _db(self) -> sqlite3.Connection:
        return sqlite3.connect(self.file, timeout=60, isolation_level=None)

    def reserve(self, model: str, nano: int) -> int:
        with closing(self._db()) as db:
            db.execute("BEGIN IMMEDIATE")
            used = db.execute("SELECT coalesce(sum(nano),0) FROM calls").fetchone()[0]
            if used + nano > self.stop:
                db.execute("ROLLBACK")
                raise Stopped("the spending stop is reached")
            row = db.execute(
                "INSERT INTO calls(model,nano,status,at) VALUES(?,?,'open',?)",
                (model, nano, time.time_ns()),
            ).lastrowid
            db.execute("COMMIT")
        return row

    def settle(
        self, row: int, status: str, nano: int | None = None, usage: dict | None = None
    ) -> None:
        """Without an amount the whole reservation stays counted."""
        counts = [(usage or {}).get(p) for p in PARTS]
        with closing(self._db()) as db:
            db.execute(
                "UPDATE calls SET status=?, nano=coalesce(?,nano), input=?, written=?, read=?, output=? "
                "WHERE id=? AND status='open'",
                (status, nano, *counts, row),
            )

    def spent(self) -> float:
        with closing(self._db()) as db:
            return (
                db.execute("SELECT coalesce(sum(nano),0) FROM calls").fetchone()[0]
                / NANO
            )


def _content(m: dict) -> list[dict]:
    if m["role"] == "assistant":
        return m["keep"]
    return [
        *(
            dict(type="tool_result", tool_use_id=r["id"], content=r["text"])
            for r in m.get("results", [])
        ),
        *([dict(type="text", text=m["text"])] if m.get("text") else []),
    ]


def request(
    model: str, system: str, tools: list[dict], messages: list[dict], call: bool
) -> dict:
    turns: list[dict] = []
    for m in messages:
        if turns and turns[-1]["role"] == m["role"] == "user":
            turns[-1]["content"] += _content(m)
        else:
            turns.append(dict(role=m["role"], content=_content(m)))
    return dict(
        model=model,
        max_tokens=MAX_OUTPUT,
        system=system,
        tools=[
            dict(
                name=t["name"],
                description=t["description"],
                input_schema=t["parameters"],
            )
            for t in tools
        ],
        tool_choice=dict(type="auto" if call else "none"),
        thinking=dict(type="adaptive", display="summarized"),
        output_config=dict(effort="medium"),
        cache_control=dict(type="ephemeral"),
        messages=turns,
    )


class Claude:
    def __init__(self, model: str, ledger: Ledger, post, wait=time.sleep):
        self.model, self.ledger, self.post, self.wait = model, ledger, post, wait

    def _bound(self, body: bytes) -> int:
        """No text has more tokens than bytes. All of it is priced as a cache write, the dearest input."""
        return cost(
            self.model,
            dict(
                cache_creation_input_tokens=len(body) + 4096, output_tokens=MAX_OUTPUT
            ),
        )

    def _send(self, body: bytes) -> dict:
        for pause in (*WAITS, None):
            row = self.ledger.reserve(self.model, self._bound(body))
            try:
                status, raw = self.post(body)
            except (OSError, http.client.HTTPException):
                status, raw = 0, b""
                self.ledger.settle(row, "no answer")
            if status == 200:
                return self._settled(row, raw)
            if status:
                # An error answer is not billed.
                self.ledger.settle(row, f"http {status}", 0)
                if status not in AGAIN:
                    raise Stopped(f"the request ended with http {status}")
            if pause is not None:
                self.wait(pause)
        raise Stopped("five attempts brought no answer")

    def _settled(self, row: int, raw: bytes) -> dict:
        try:
            got = json.loads(raw)
            usage = got["usage"]
            if not {"input_tokens", "output_tokens"} <= set(usage):
                raise ValueError("no usage")
            nano = cost(self.model, {p: usage.get(p) or 0 for p in PARTS})
        except (ValueError, KeyError, TypeError):
            self.ledger.settle(row, "unreadable")
            raise Stopped("an answer could not be read") from None
        served = got.get("model")
        if type(served) is not str or not re.fullmatch(
            re.escape(self.model) + r"(-\d{8})?", served
        ):
            self.ledger.settle(row, "another model")
            raise Stopped("another model answered")
        self.ledger.settle(row, "done", nano, usage)
        return got

    def __call__(
        self, system: str, tools: list[dict], messages: list[dict], call: bool
    ) -> dict:
        body = json.dumps(
            request(self.model, system, tools, messages, call), ensure_ascii=False
        ).encode()
        got = self._send(body)
        parts, stop = got["content"], got["stop_reason"]
        return dict(
            text="".join(p["text"] for p in parts if p["type"] == "text"),
            calls=[
                dict(id=p["id"], name=p["name"], args=p["input"])
                for p in parts
                if p["type"] == "tool_use"
            ],
            thought="\n".join(
                p["thinking"]
                for p in parts
                if p["type"] == "thinking" and p["thinking"]
            ),
            keep=parts,
            usage={p: got["usage"].get(p) or 0 for p in PARTS},
            cut=stop == "max_tokens",
            stop=None if stop in ("end_turn", "tool_use") else stop,
        )


def read_key() -> str:
    file = Path.home() / ".config/simurgh/keys.env"
    with os.fdopen(os.open(file, os.O_RDONLY | os.O_NOFOLLOW)) as stream:
        about = os.fstat(stream.fileno())
        if about.st_uid != os.getuid() or stat.S_IMODE(about.st_mode) & 0o077:
            raise Stopped("the key file is open to others")
        found = re.findall(
            r"""^(?:export )?ANTHROPIC_API_KEY=["']?([^"'\s]+)""", stream.read(), re.M
        )
    if len(found) != 1:
        raise Stopped("one key is needed")
    return found[0]


def poster(key: str):
    """Straight to the provider: no proxy, no redirect and no log."""
    context = ssl.create_default_context()

    def post(body: bytes) -> tuple[int, bytes]:
        line = http.client.HTTPSConnection(
            "api.anthropic.com", timeout=300, context=context
        )
        try:
            line.request(
                "POST",
                "/v1/messages",
                body,
                {
                    "content-type": "application/json",
                    "x-api-key": key,
                    "anthropic-version": VERSION,
                },
            )
            answer = line.getresponse()
            return answer.status, answer.read()
        finally:
            line.close()

    return post

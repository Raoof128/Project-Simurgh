"""Paid, bounded OpenAI Responses transport. No provider routing or automatic retries.

A single private directory binds the budget, tariff and reservations for a campaign.
Every caller must share that directory. No prompt, response body or key is persisted.
"""

from __future__ import annotations

import http.client
import os
import sqlite3
import ssl
import time
from contextlib import closing, contextmanager
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from pathlib import Path
from typing import Iterator

from adapters import common
from contracts import sha, wire

NANO = 1_000_000_000
MAX_WIRE = 65536
FIELDS = {
    "model",
    "store",
    "input",
    "tools",
    "service_tier",
    "max_output_tokens",
    "parallel_tool_calls",
    "instructions",
    "reasoning",
    "text",
    "include",
}


class TransportError(RuntimeError):
    """No response can be released to the caller."""


class BudgetError(TransportError):
    """The proposed worst-case charge would exceed the shared ledger cap."""


def _amount(value: float, *, cap: bool = False) -> int:
    # Round the tariff up per token. Never round the campaign ceiling up.
    if type(value) not in (int, float) or not 0 < value <= (100 if cap else 10000):
        raise TransportError("unsafe cap or tariff")
    scale = NANO if cap else NANO // 1_000_000
    return int(
        (Decimal(str(value)) * scale).to_integral_value(
            rounding=ROUND_FLOOR if cap else ROUND_CEILING
        )
    )


def _text_item(item: dict) -> bool:
    if type(item) is not dict:
        return False
    kind = item.get("type", "message")
    if kind == "message":
        content = item.get("content")
        return type(content) is str or (
            type(content) is list
            and all(
                type(p) is dict
                and p.get("type") in ("input_text", "output_text")
                and type(p.get("text")) is str
                for p in content
            )
        )
    if kind == "function_call":
        return type(item.get("arguments")) is str
    if kind == "function_call_output":
        return type(item.get("output")) is str
    # Opaque continuation items are passed only within this route. No item_reference,
    # file, image or server-side conversation can add unmetered context.
    return kind == "reasoning" and type(item.get("encrypted_content")) is str


def _request(params: dict, prices: dict) -> tuple[bytes, str, int]:
    try:
        common.bounded(params)
        body = wire(params)
        if len(body) > MAX_WIRE:
            raise TransportError("request exceeds byte cap")
        # Validate the exact bytes to be sent, independent of later caller mutations.
        p = common.decode(body)
        content = p["input"]
        model = p["model"]
        output = p["max_output_tokens"]
        tools = p.get("tools", [])
        if (
            not p.keys() <= FIELDS
            or model not in prices
            or p.get("store") is not False
            or p.get("service_tier", "default") != "default"
            or type(output) is not int
            or not 1 <= output <= 1024
            or not content
            or not (
                type(content) is str
                or (type(content) is list and all(_text_item(i) for i in content))
            )
            or type(tools) is not list
            or any(t["type"] != "function" for t in tools)
            or p.get("parallel_tool_calls", False) is not False
        ):
            raise TransportError("unsupported request")
        return body, model, output
    except (TypeError, ValueError, KeyError, OverflowError, RecursionError):
        raise TransportError("invalid request") from None


class Transport:
    def __init__(
        self,
        folder: Path,
        rates: dict[str, tuple[float, float]],
        *,
        cap_usd: float = 100,
        timeout: float = 90,
    ):
        self._cap = _amount(cap_usd, cap=True)
        if type(timeout) not in (int, float) or not 0 < timeout <= 180:
            raise TransportError("invalid timeout")
        self._timeout = timeout
        if not rates or any(
            not common.identifier(k) or len(pair) != 2 for k, pair in rates.items()
        ):
            raise TransportError("invalid model tariff")
        self._prices = {k: (_amount(i), _amount(o)) for k, (i, o) in rates.items()}
        self._binding = wire(
            {"cap_nano": self._cap, "tariff": self._prices, "schema": 1}
        )
        self.path = Path(folder) / "spend.sqlite"
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if self.path.parent.is_symlink() or self.path.is_symlink():
                raise TransportError("unsafe ledger path")
            # touch(exist_ok=True) changes mtime on re-open. Use exclusive creation.
            try:
                self.path.touch(mode=0o600, exist_ok=False)
            except FileExistsError:
                pass
        except OSError:
            raise TransportError("ledger unavailable") from None
        with self._db(init=True) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS policy(id INTEGER PRIMARY KEY CHECK(id=1), binding BLOB, stopped INTEGER)"
            )
            db.execute("""CREATE TABLE IF NOT EXISTS requests(
               event_id INTEGER PRIMARY KEY, model TEXT, request_sha256 TEXT,
               input_bound INTEGER, output_bound INTEGER, reservation_nano INTEGER,
               committed_nano INTEGER, status TEXT, started_ns INTEGER, latency_ms INTEGER,
               response_id TEXT, input_tokens INTEGER, output_tokens INTEGER)""")
            db.execute("INSERT OR IGNORE INTO policy VALUES(1,?,0)", (self._binding,))
            self._check(db)

    def _check(self, db: sqlite3.Connection) -> bool:
        row = db.execute("SELECT binding,stopped FROM policy WHERE id=1").fetchone()
        if not row or row[0] != self._binding:
            raise TransportError("campaign configuration mismatch")
        return bool(row[1])

    @contextmanager
    def _db(self, *, init: bool = False) -> Iterator[sqlite3.Connection]:
        try:
            with closing(
                sqlite3.connect(
                    self.path.absolute().as_uri() + "?mode=rw", uri=True, timeout=10
                )
            ) as db:
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    if not init:
                        self._check(db)
                    yield db
        except (OSError, sqlite3.Error):
            raise TransportError("ledger unavailable") from None

    def _reserve(self, model: str, body: bytes, output: int) -> int:
        # This bound assumes the approved, short text-only fixtures and tariffs.
        incoming, outgoing = self._prices[model]
        bound = len(body) + 4096
        charge = bound * incoming + output * outgoing
        with self._db() as db:
            if self._check(db):
                raise TransportError("campaign stopped")
            total = db.execute(
                "SELECT coalesce(sum(committed_nano),0) FROM requests"
            ).fetchone()[0]
            if total + charge > self._cap:
                raise BudgetError("campaign cap reached")
            event = db.execute(
                """INSERT INTO requests(model,request_sha256,input_bound,output_bound,
                    reservation_nano,committed_nano,status,started_ns)
                    VALUES(?,?,?,?,?,?,'pending',?)""",
                (model, sha(body), bound, output, charge, charge, time.time_ns()),
            ).lastrowid
            return int(event)

    def _finish(
        self, event: int, start: int, status: str, reply: dict | None = None
    ) -> str:
        elapsed = (time.monotonic_ns() - start) // 1_000_000
        rid = used_in = used_out = None
        with self._db() as db:
            model, i_max, o_max, amount = db.execute(
                """SELECT model,input_bound,output_bound,reservation_nano
                 FROM requests WHERE event_id=? AND status='pending'""",
                (event,),
            ).fetchone()
            if reply is not None:
                rid = common.identifier(reply.get("id"))
                if not rid or not rid.startswith("resp_"):
                    rid = None
                usage = reply.get("usage")
                if type(usage) is dict:
                    a, b = usage.get("input_tokens"), usage.get("output_tokens")
                    if (
                        type(a) is int
                        and type(b) is int
                        and 0 < a <= 100000000
                        and 0 <= b <= 100000000
                        and usage.get("total_tokens", a + b) == a + b
                    ):
                        used_in, used_out = a, b
                        x, y = self._prices[model]
                        cost = a * x + b * y
                        if a > i_max or b > o_max:
                            status = "usage_overrun"
                            amount = max(amount, cost)
                        elif reply.get("service_tier", "default") != "default":
                            status = "unexpected_tier"
                        else:
                            amount = cost
                if used_in is None:
                    status = "unknown_usage"
            if status in (
                "usage_overrun",
                "unexpected_tier",
                "unknown_usage",
                "invalid_response",
            ):
                db.execute("UPDATE policy SET stopped=1 WHERE id=1")
            db.execute(
                """UPDATE requests SET status=?,committed_nano=?,latency_ms=?,response_id=?,
                  input_tokens=?,output_tokens=? WHERE event_id=?""",
                (status, amount, elapsed, rid, used_in, used_out, event),
            )
        return status

    def __call__(self, params: dict) -> dict:
        body, model, output = _request(params, self._prices)
        key = os.environ.get("OPENAI_API_KEY", "")
        if (
            not key
            or not key.isascii()
            or not key.isprintable()
            or any(c.isspace() for c in key)
        ):
            raise TransportError("missing or invalid API credential")
        event = self._reserve(model, body, output)
        start = time.monotonic_ns()
        reply = None
        status = "transport_error"
        try:
            # No SDK retries, HTTP redirects, proxies, debug logs or TLS key logs.
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.load_default_certs()
            with closing(
                http.client.HTTPSConnection(
                    "api.openai.com", context=context, timeout=self._timeout
                )
            ) as conn:
                conn.request(
                    "POST",
                    "/v1/responses",
                    body=body,
                    headers={
                        "Authorization": "Bearer " + key,
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                )
                res = conn.getresponse()
                status = f"http_{res.status}"
                if res.status == 200:
                    status = "invalid_response"
                    obj = common.decode(res.read(common.MAX_BYTES + 1))
                    if type(obj) is dict:
                        reply = obj
                        status = "settled"
        except (
            OSError,
            http.client.HTTPException,
            ValueError,
            TypeError,
            RecursionError,
            OverflowError,
        ):
            pass
        status = self._finish(event, start, status, reply)
        if status != "settled" or reply is None:
            raise TransportError(f"event {event}: {status}")
        return reply

    def summary(self) -> dict:
        with self._db() as db:
            totals = db.execute("""SELECT coalesce(sum(committed_nano),0),
                coalesce(sum(CASE WHEN status='settled' THEN committed_nano ELSE 0 END),0),
                coalesce(sum(input_tokens),0),coalesce(sum(output_tokens),0)
                FROM requests""").fetchone()
            counts = dict(
                db.execute("SELECT status,count(*) FROM requests GROUP BY status")
            )
            return {
                "requests": sum(counts.values()),
                "counts": counts,
                "committed_usd": totals[0] / NANO,
                "estimated_usd": totals[1] / NANO,
                "retained_usd": (totals[0] - totals[1]) / NANO,
                "cap_usd": self._cap / NANO,
                "input_tokens": totals[2],
                "output_tokens": totals[3],
                "stopped": self._check(db),
            }

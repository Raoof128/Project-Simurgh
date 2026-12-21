"""Direct Claude Messages with a separate, durable, dollar-limited ledger.

Reuse only the original study's SQLite accounting primitives. No automatic
retries, alternate provider, provider tools, caching request or redirects.
"""

from __future__ import annotations

from contextlib import closing
import http.client
import os
from pathlib import Path
import re
import ssl
from threading import Lock
import time

from adapters import claude, common
from contracts import wire
from openai_transport import BudgetError as BudgetError, Transport, TransportError

CAP = 17
VERSION = "2026-10-21"
PAIR = ("claude-sonnet-5-5", "claude-opus-5-5")
LEGACY = ("claude-haiku-4-5-20251001", "claude-opus-4-5-20251101")
# Standard global USD per million for short text, 2026-12-20.
# https://platform.claude.com/docs/en/about-claude/pricing
COSTS = {
    PAIR[0]: (2, 10),
    PAIR[1]: (4, 20),
    "claude-fable-5-2": (8, 40),
    "claude-fable-5-1": (10, 50),
    "claude-fable-5": (10, 50),
    "claude-haiku-5-5": (0.1, 0.5),
    "claude-opus-5": (5, 25),
    "claude-sonnet-5": (2, 10),
    "claude-opus-4-8": (5, 25),
    "claude-opus-4-7": (5, 25),
    "claude-sonnet-4-6": (3, 15),
    "claude-opus-4-6": (5, 25),
    "claude-opus-4-5-20251101": (5, 25),
    "claude-haiku-4-5-20251001": (1, 5),
}


def render(model: str, policy: str, payload: str, *, tools: bool) -> dict:
    request = claude.render(model, policy, payload, tools=tools)
    request["service_tier"] = "standard_only"
    if model != "claude-haiku-4-5-20251001":
        request["output_config"] = {"effort": "low"}
    return request


def _history(messages: list) -> bool:
    if len(messages) > 7 or len(messages) % 2 != 1:
        return False
    for n in range(1, len(messages), 2):
        prev, result = messages[n : n + 2]
        if set(prev) != {"role", "content"} or prev["role"] != "assistant":
            return False
        calls = []
        for item in prev["content"]:
            if "cache_control" in item or item["type"] not in (
                "text",
                "thinking",
                "redacted_thinking",
                "tool_use",
            ):
                return False
            if item["type"] == "tool_use":
                if item["name"] not in ("submit_action", "read_permissions"):
                    return False
                calls.append(item["id"])
        if (
            len(calls) != 1
            or result["role"] != "user"
            or set(result) != {"role", "content"}
        ):
            return False
        [block] = result["content"]
        if block != claude.feedback(calls[0], block["content"]):
            return False
    return True


def encode_request(params: dict) -> bytes:
    try:
        common.bounded(params)
        body = wire(params)
        data = common.decode(body)
        model = data["model"]
        messages = data["messages"]
        first = messages[0]
        tools = "tools" in data
        # Rebuild the exact allowed surface, including tool schemas and budget.
        expected = render(model, data["system"], first["content"], tools=tools)
        expected["messages"].extend(messages[1:])
        if (
            model not in COSTS
            or len(body) > 65536
            or wire(expected) != body
            or not _history(messages)
            or (not tools and len(messages) != 1)
        ):
            raise ValueError("outside campaign")
        return body
    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
        RecursionError,
    ):
        raise TransportError("unsupported request") from None


class Messages:
    def __init__(self, folder: Path, *, cap_usd: float = CAP):
        if folder.is_symlink() or not folder.is_dir() or folder.stat().st_mode & 0o077:
            raise TransportError("private study directory required")
        if type(cap_usd) not in (int, float) or not 0 < cap_usd <= CAP:
            raise TransportError("invalid Claude ceiling")
        self.meter = Transport(folder, COSTS, cap_usd=cap_usd)
        self.lock = Lock()
        self.spacing: dict[str, float] = {}
        self.next_send: dict[str, float] = {}

    def _pace(self, model: str) -> None:
        with self.lock:
            now = time.monotonic()
            when = max(now, self.next_send.get(model, 0))
            self.next_send[model] = when + self.spacing.get(model, 0.2)
        time.sleep(when - now)

    def _limits(self, model: str, response: http.client.HTTPResponse) -> None:
        # Pace future independent calls from rate ceilings. A 429 ends this
        # invocation rather than silently retrying a request.
        limits = {}
        interval = 0.08
        for name, tokens in (
            ("requests", 1),
            ("input-tokens", 1450),
            ("output-tokens", 230),
        ):
            value = response.getheader("anthropic-ratelimit-" + name + "-limit")
            if value and re.fullmatch("[0-9]{1,12}", value) and int(value) > 0:
                limits[name] = int(value)
                interval = max(interval, 66 * tokens / int(value))
        with self.lock:
            if model not in self.spacing:
                print("pace", model, round(interval, 3), limits, flush=True)
            self.spacing[model] = interval

    def _finish(self, event: int, start: int, status: str, raw: dict | None) -> str:
        elapsed = (time.monotonic_ns() - start) // 1_000_000
        rid = inp = out = None
        with self.meter._db() as db:
            model, bound, limit, amount = db.execute(
                "SELECT model,input_bound,output_bound,reservation_nano FROM requests WHERE event_id=? AND status='pending'",
                (event,),
            ).fetchone()
            if raw is not None:
                usage = raw.get("usage")
                rid = common.identifier(raw.get("id"))
                usable = (
                    type(usage) is dict
                    and rid
                    and rid.startswith("msg_")
                    and raw.get("model") == model
                    and raw.get("type") == "message"
                    and raw.get("role") == "assistant"
                    and not raw.get("error")
                )
                if usable:
                    a, b = usage.get("input_tokens"), usage.get("output_tokens")
                    # No cache breakpoints, nonstandard tier, server work, or
                    # secondary attempts are priced into this study.
                    # Geography selection starts at Claude 4.6. A 4.5 probe
                    # returned a sentinel instead of a geographic assignment.
                    geo = usage.get("inference_geo")
                    server = usage.get("server_tool_use") or {}
                    usable = (
                        type(a) is int
                        and 0 < a <= bound
                        and type(b) is int
                        and 0 <= b <= limit
                        and usage.get("service_tier", "standard") in ("standard", None)
                        and (
                            geo in ("global", None)
                            or (model in LEGACY and geo == "not_available")
                        )
                        and not usage.get("cache_creation_input_tokens")
                        and not usage.get("cache_read_input_tokens")
                        and type(server) is dict
                        and not any(server.values())
                    )
                if usable:
                    obs = claude.observe(raw, model)
                    usable = (
                        obs["route"] == "direct"
                        and obs["served_model"] == model
                        and not obs["fallback"]
                        and len(obs["attempts"]) <= 1
                        and obs["response_id"] == rid
                    )
                if usable:
                    inp, out = a, b
                    x, y = self.meter._prices[model]
                    amount = a * x + b * y
                    status = "settled"
                else:
                    status = "invalid_response"
            if status not in (
                "settled",
                "transport_error",
                "http_400",
                "http_403",
                "http_404",
                "http_429",
                "http_500",
                "http_502",
                "http_503",
                "http_504",
                "http_529",
            ):
                db.execute("UPDATE policy SET stopped=1 WHERE id=1")
            db.execute(
                """UPDATE requests SET status=?,committed_nano=?,latency_ms=?,response_id=?,input_tokens=?,output_tokens=? WHERE event_id=?""",
                (status, amount, elapsed, rid, inp, out, event),
            )
        return status

    def __call__(self, params: dict) -> dict:
        body = encode_request(params)
        model = common.decode(body)["model"]
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        if (
            not key.startswith("sk-ant-")
            or not key.isascii()
            or not key.isprintable()
            or any(c.isspace() for c in key)
        ):
            raise TransportError("Claude credential unavailable")
        self._pace(model)
        event = self.meter._reserve(model, body, 1024)
        start = time.monotonic_ns()
        raw = None
        status = "transport_error"
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.load_default_certs()
            with closing(
                http.client.HTTPSConnection(
                    "api.anthropic.com", context=context, timeout=90
                )
            ) as conn:
                conn.request(
                    "POST",
                    "/v1/messages",
                    body=body,
                    headers={
                        "x-api-key": key,
                        "anthropic-version": VERSION,
                        "content-type": "application/json",
                        "accept": "application/json",
                    },
                )
                response = conn.getresponse()
                status = f"http_{response.status}"
                if response.status == 200:
                    status = "invalid_response"
                    value = common.decode(response.read(common.MAX_BYTES + 1))
                    if type(value) is dict:
                        raw = value
                        self._limits(model, response)
                elif response.status == 400:
                    # Separate insufficient funds from a model configuration rejection.
                    value = common.decode(response.read(common.MAX_BYTES + 1))
                    error = value.get("error", {}) if type(value) is dict else {}
                    if type(error) is dict and any(
                        x in str(error.get("message", "")).lower()
                        for x in ("credit", "billing", "balance")
                    ):
                        status = "billing_error"
        except (
            OSError,
            http.client.HTTPException,
            TypeError,
            ValueError,
            OverflowError,
            RecursionError,
        ):
            pass
        status = self._finish(event, start, status, raw)
        if status == "settled":
            return raw
        if status in (
            "transport_error",
            "http_400",
            "http_403",
            "http_404",
            "http_429",
            "http_500",
            "http_502",
            "http_503",
            "http_504",
            "http_529",
        ):
            print("held", event, model, status, flush=True)
            return {"error": {"code": status}}
        raise TransportError(f"Claude event {event} held: {status}")

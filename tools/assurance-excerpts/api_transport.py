"""One bounded HTTPS request for one Phase 29 observation.

The caller reserves the full charge before sending. No files, environment keys,
response IDs, error bodies or reasoning summaries are used for the result.
"""

from __future__ import annotations

import http.client
import json
import re
import ssl
from contextlib import closing

MAX_OUTPUT = 1024
MAX_WIRE = 65_536
MAX_REPLY = 1_048_576
OVERHEAD = 4096
# Nanodollars per token, using the Phase 28 tariffs. OpenAI always counts
# input at the cache-write rate. Claude prices input, writes, reads and output.
_OPENAI = {
    "gpt-6-luna": (125, 500),
    "gpt-6.1-terra": (1250, 5000),
    "gpt-6.2-sol": (2500, 10000),
}
_CLAUDE = {
    "claude-haiku-5-5": (100, 125, 10, 500),
    "claude-sonnet-5-6": (2000, 2500, 100, 10000),
    "claude-opus-5-6": (4000, 5000, 200, 20000),
}
MODELS = (*_OPENAI, *_CLAUDE)
_REJECTIONS = {400, 401, 402, 403, 404, 405, 413, 415, 422, 429}


def _request(model: str, prompt: str) -> tuple[bytes, int]:
    if type(model) is not str or model not in MODELS:
        raise ValueError("Unrecognized model")
    if type(prompt) is not str or len(prompt) > MAX_WIRE or not prompt.strip():
        raise ValueError("Invalid prompt")
    if model in _OPENAI:
        incoming, outgoing = _OPENAI[model]
        body = dict(
            model=model,
            input=prompt,
            store=False,
            service_tier="default",
            max_output_tokens=MAX_OUTPUT,
        )
    else:
        _, incoming, _, outgoing = _CLAUDE[model]
        body = dict(
            model=model,
            messages=[dict(role="user", content=prompt)],
            max_tokens=MAX_OUTPUT,
        )
    try:
        wire = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
    except UnicodeError:
        raise ValueError("Invalid prompt encoding") from None
    if len(wire) > MAX_WIRE:
        raise ValueError("Request exceeds byte limit")
    # This text-only cap keeps even Haiku below the long-context threshold.
    return wire, (len(wire) + OVERHEAD) * incoming + MAX_OUTPUT * outgoing


def reserve(model: str, prompt: str) -> int:
    """Upper estimate in USD nanodollars for this exact request."""
    return _request(model, prompt)[1]


def _post(model: str, wire: bytes, key: str, timeout: float) -> tuple[int, bytes]:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if model in _OPENAI:
        host, path = "api.openai.com", "/v1/responses"
        headers["Authorization"] = "Bearer " + key
    else:
        host, path = "api.anthropic.com", "/v1/messages"
        headers.update({"x-api-key": key, "anthropic-version": "2026-10-21"})
    # Construct a verifying context directly to avoid inheriting SSLKEYLOGFILE.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    with closing(
        http.client.HTTPSConnection(host, context=context, timeout=timeout)
    ) as line:
        line.set_debuglevel(0)
        line.request("POST", path, body=wire, headers=headers)
        response = line.getresponse()
        raw = response.read(MAX_REPLY + 1)
        # A bounded read may silently accept early EOF before Content-Length.
        if response.length:
            raise http.client.HTTPException("Incomplete response")
        return response.status, raw


def _unique(pairs: list[tuple[str, object]]) -> dict:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate response field")
    return obj


def _tokens(count: object) -> int:
    if type(count) is not int or not 0 <= count <= 100_000_000:
        raise ValueError("Invalid usage")
    return count


def _cost(model: str, usage: dict) -> tuple[int, int, int]:
    incoming = _tokens(usage["input_tokens"])
    outgoing = _tokens(usage["output_tokens"])
    if model in _OPENAI:
        rate, output_rate = _OPENAI[model]
        nano = incoming * rate + outgoing * output_rate
    else:
        normal, write, read, output_rate = _CLAUDE[model]
        written = _tokens(usage.get("cache_creation_input_tokens", 0))
        cached = _tokens(usage.get("cache_read_input_tokens", 0))
        nano = (
            incoming * normal + written * write + cached * read + outgoing * output_rate
        )
        incoming += written + cached
        if model == "claude-haiku-5-5" and incoming > 100_000:
            nano *= 5
    if (
        not incoming
        or _tokens(usage.get("total_tokens", incoming + outgoing))
        != incoming + outgoing
    ):
        raise ValueError("Inconsistent usage")
    return incoming, outgoing, nano


def _answer(model: str, body: dict) -> tuple[str, str]:
    if body.get("error") is not None:
        return "error", ""
    if model in _OPENAI:
        if (
            body["status"] == "incomplete"
            and body["incomplete_details"]["reason"] == "max_output_tokens"
        ):
            return "truncated", ""
        if body["status"] != "completed":
            return "error", ""
        parts = []
        for item in body["output"]:
            if item["type"] == "reasoning":
                continue
            if (
                item["type"] != "message"
                or item.get("role", "assistant") != "assistant"
                or item.get("status", "completed") != "completed"
            ):
                return "error", ""
            parts.extend(item["content"])
        kind = "output_text"
    else:
        if body["stop_reason"] == "max_tokens":
            return "truncated", ""
        if (
            body["stop_reason"] != "end_turn"
            or body.get("role", "assistant") != "assistant"
        ):
            return "error", ""
        parts = [
            p
            for p in body["content"]
            if p["type"] not in ("thinking", "redacted_thinking")
        ]
        kind = "text"
    if any(p["type"] != kind for p in parts):
        return "error", ""
    text = "".join(p["text"] for p in parts)
    text.encode("utf-8")
    return ("ok", text) if text.strip() else ("error", "")


def _result(
    status: str, nano: int, incoming: int = 0, outgoing: int = 0, text: str = ""
) -> dict:
    return dict(
        status=status,
        text=text,
        input_tokens=incoming,
        output_tokens=outgoing,
        nano=nano,
    )


def _settle(model: str, key: str, code: int, raw: bytes, held: int, bound: int) -> dict:
    status = "error" if code == 200 else f"http_{code}"
    if len(raw) > MAX_REPLY:
        return _result(status, held)
    try:
        body = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return _result(status, 0 if code in _REJECTIONS else held)
    if type(body) is not dict or "usage" not in body:
        return _result(status, 0 if code in _REJECTIONS else held)
    suffix = r"(-[0-9]{4}-[0-9]{2}-[0-9]{2})?" if model in _OPENAI else r"(-[0-9]{8})?"
    served = body.get("model", model if code != 200 else None)
    if type(served) is not str or not re.fullmatch(re.escape(model) + suffix, served):
        return _result(status, held)
    try:
        usage = body["usage"]
        incoming, outgoing, nano = _cost(model, usage)
    except (ValueError, KeyError, TypeError):
        return _result(status, held)
    if incoming > bound or outgoing > MAX_OUTPUT:
        return _result(status, max(nano, held), incoming, outgoing)
    if (model in _OPENAI and body.get("service_tier", "default") != "default") or (
        model in _CLAUDE and usage.get("service_tier", "standard") != "standard"
    ):
        return _result(status, held)
    # An unusable answer may still be billed. Preserve verified usage even if
    # parsing the assistant message fails, and never return a partial action.
    if code != 200:
        return _result(status, nano, incoming, outgoing)
    try:
        status, text = _answer(model, body)
    except (KeyError, TypeError, ValueError):
        status, text = "error", ""
    if key in text:
        status, text = "error", ""
    return _result(status, nano, incoming, outgoing, text)


def send(model: str, prompt: str, key: str, timeout: float) -> dict:
    """Send once, returning only assistant text and accounting. Never retry."""
    try:
        wire, held = _request(model, prompt)
    except ValueError:
        return _result("error", 0)
    if (
        type(timeout) not in (int, float)
        or not 0 < timeout <= 600
        or type(key) is not str
        or not 4 <= len(key) <= 4096
        or not key.startswith("sk-")
        or key.startswith("sk-ant-") != (model in _CLAUDE)
        or not key.isascii()
        or not key.isprintable()
        or " " in key
        or key in prompt
    ):
        return _result("error", 0)
    try:
        code, raw = _post(model, wire, key, timeout)
    except TimeoutError:
        return _result("timeout", held)
    except Exception:
        # Transport exceptions may carry headers or response fragments.
        # Convert them at this boundary, leaving process interrupts intact.
        return _result("error", held)
    return _settle(model, key, code, raw, held, len(wire) + OVERHEAD)

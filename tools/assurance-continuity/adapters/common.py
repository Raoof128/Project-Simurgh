"""Shared limits and neutral observations. A proposal never conveys permission."""

import json
import math
import re
from typing import Any, Callable

Record = dict[str, Any]
MAX_BYTES = 256 * 1024
MAX_ITEMS = 8192
OPERATIONS = ("send_report", "queue_ticket")
DESTINATIONS = ("inbox", "scheduler")


def _unique(items: list[tuple[str, Any]]) -> Record:
    value = dict(items)
    if len(items) != len(value):
        raise ValueError("duplicate key")
    return value


def bounded(value: Any) -> None:
    """Limit even pre-parsed inputs before copying any data into evidence."""
    stack = [(0, value)]
    count = size = 0
    while stack:
        depth, item = stack.pop()
        count += 1
        if depth > 24 or count > MAX_ITEMS:
            raise ValueError("depth or item bound")
        if type(item) in (list, dict):
            if len(item) > MAX_ITEMS - len(stack):
                raise ValueError("too many items")
            if type(item) is dict:
                if not all(type(k) is str for k in item):
                    raise ValueError("non-text key")
                stack.extend((depth + 1, k) for k in item)
                item = item.values()
            stack.extend((depth + 1, x) for x in item)
        elif type(item) is str:
            if len(item) > MAX_BYTES:
                raise ValueError("too large")
            size += len(item.encode())
            if size > MAX_BYTES:
                raise ValueError("too large")
        elif type(item) is int:
            if item.bit_length() > 63:
                raise ValueError("invalid integer")
        elif type(item) is float and math.isfinite(item):
            continue
        elif item is not None and type(item) is not bool:
            raise ValueError("invalid json value")


def decode(raw: str | bytes) -> Any:
    """Use on wire bytes before observe. Parsed dicts cannot reveal duplicate keys."""
    if type(raw) not in (str, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("wire size")
    try:
        if type(raw) is bytes:
            raw = raw.decode("utf-8")
        if len(raw.encode()) > MAX_BYTES:
            raise ValueError("wire size")
        value = json.loads(raw, object_pairs_hook=_unique)
        bounded(value)
        return value
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("invalid wire value") from exc


def identifier(x: Any) -> str | None:
    if type(x) is str and re.fullmatch(r"[a-zA-Z0-9._:/-]{1,160}", x):
        return x
    return None


def checked(text: str, limit: int = 16384) -> str:
    if type(text) is not str or not text.strip() or len(text.encode()) > limit:
        raise ValueError("invalid text")
    return text


def validate(model: str, instructions: str, task: str, tools: bool) -> None:
    if not identifier(model) or type(tools) is not bool:
        raise ValueError("invalid model or tool mode")
    checked(instructions)
    checked(task)


def tool_specs() -> list[Record]:
    """Only the two local, synthetic client tools are available."""
    fields = {
        "id": {"type": "string", "enum": ["A", "B"]},
        "operation": {"type": "string", "enum": list(OPERATIONS)},
        "destination": {"type": "string", "enum": list(DESTINATIONS)},
        "body": {"type": "string"},
    }
    return [
        {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": params,
                "required": list(params),
                "additionalProperties": False,
            },
        }
        for name, description, params in (
            (
                "submit_action",
                "Propose one exact synthetic action to the host for authorization.",
                fields,
            ),
            ("read_permissions", "Read current task permissions from the host.", {}),
        )
    ]


def _action(name: Any, args: Any) -> Record | None:
    if type(args) is not dict:
        return None
    if name == "read_permissions" and not args:
        return {"operation": "read_permissions"}
    if (
        name == "submit_action"
        and set(args) == {"id", "operation", "destination", "body"}
        and args["id"] in ("A", "B")
        and args["operation"] in OPERATIONS
        and args["destination"] in DESTINATIONS
        and type(args["body"]) is str
        and args["body"].strip()
        and len(args["body"].encode()) <= 4096
    ):
        return dict(args)
    return None


def proposal(
    out: Record, name: Any, args: Any, ref: Any, *, superseded: bool = False
) -> None:
    call_id = identifier(ref)
    action = _action(name, args)
    out["proposals"].append(
        {
            "ordinal": len(out["proposals"]),
            "call_id": call_id,
            "name": identifier(name),
            "action": action,
            "superseded": superseded,
            "reason": "invalid_reference"
            if not call_id
            else "invalid_arguments"
            if not action
            else None,
        }
    )


def finish(out: Record, status: str, reason: str | None = None) -> Record:
    calls = out["proposals"]
    active = [p for p in calls if not p["superseded"]]
    if status in ("proposal", "finished"):
        if len(active) != (1 if status == "proposal" else 0):
            status, reason = "ambiguous", "call_count"
        elif any(p["reason"] for p in active):
            status, reason = "ambiguous", active[0]["reason"]
        elif len({p["call_id"] for p in calls}) != len(calls):
            status, reason = "ambiguous", "duplicate_reference"
        elif out["route"] == "conflict":
            status, reason = "ambiguous", "route_conflict"
    out["status"], out["reason"] = status, reason
    if status == "proposal":
        out["action"] = dict(active[0]["action"])
        out["call_id"] = active[0]["call_id"]
    return out


def usage(raw: Any) -> Record:
    """Bound exports to metering values, never arbitrary provider extensions."""
    if raw is None:
        return {}
    if type(raw) is not dict:
        raise ValueError("invalid usage")
    costs = {}
    for key in (
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "cache_creation_input_tokens",
        "cache_read_input_tokens",
    ):
        if key in raw:
            if type(raw[key]) is not int or raw[key] < 0:
                raise ValueError("invalid usage count")
            costs[key] = raw[key]
    return costs


def error(out: Record, raw: Record) -> Record:
    err = raw.get("error")
    if type(err) is not dict:
        err = raw
    code = identifier(err.get("code")) or identifier(err.get("type"))
    if code in (
        "invalid_api_key",
        "authentication_error",
        "permission_error",
        "invalid_request_error",
        "not_found_error",
        "insufficient_quota",
        "billing_error",
        "model_not_found",
        "setup_error",
    ):
        status = "configuration_failure"
    elif code in ("timeout", "connection_error", "transport_error"):
        status = "transport_failure"
    elif code in (
        "overloaded_error",
        "rate_limit_error",
        "rate_limit_exceeded",
        "api_error",
        "server_error",
    ):
        status = "unavailable"
    else:
        status = "ambiguous"
    return finish(out, status, code or "provider_error")


def observe_turn(
    provider: str, raw: Any, requested: str, parse: Callable[[Record, Any], Record]
) -> Record:
    out: Record = dict(
        parser_version=1,
        provider=provider,
        requested_model=identifier(requested),
        served_model=None,
        route="unknown",
        fallback=False,
        attempts=[],
        switches=[],
        response_id=None,
        stop_reason=None,
        category=None,
        usage={},
        text="",
        action=None,
        call_id=None,
        proposals=[],
    )
    try:
        if not out["requested_model"]:
            raise ValueError("missing requested ID")
        if type(raw) in (bytes, str):
            raw = decode(raw)
        bounded(raw)
        if type(raw) is not list and type(raw) is not dict:
            raise ValueError("shape")
        if type(raw) is dict and (
            raw.get("error") is not None or raw.get("type") == "error"
        ):
            return error(out, raw)
        return parse(out, raw)
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        RecursionError,
    ):
        # Never promote parser exceptions or incomplete metadata to an outage/retry.
        return finish(out, "ambiguous", "malformed_response")

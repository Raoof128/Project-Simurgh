"""Claude Messages. Observe complete responses or bounded decoded SSE event lists."""

from typing import Any

from . import common
from .common import Record


def render(model: str, instructions: str, task: str, *, tools: bool = True) -> Record:
    common.validate(model, instructions, task, tools)
    request: Record = {
        "model": model,
        "system": instructions,
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": task}],
    }
    if tools:
        request["tools"] = [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["parameters"],
            }
            for t in common.tool_specs()
        ]
        request["tool_choice"] = {"type": "auto", "disable_parallel_tool_use": True}
    return request


def feedback(call_id: str, result: str) -> Record:
    if not common.identifier(call_id):
        raise ValueError("invalid call ID")
    return {
        "type": "tool_result",
        "tool_use_id": call_id,
        "content": common.checked(result),
    }


def _assemble(events: list[Record]) -> Record | None:
    """Do not release anything on content_block_stop. The route may still change."""
    msg: Record = {}
    blocks: list[Record] = []
    block = None
    parts: list[str] = []
    stopped = False
    for pos, e in enumerate(events):
        kind = e["type"]
        if kind == "ping":
            continue
        if kind == "message_start" and not msg:
            msg = e["message"].copy()
            if (
                not msg
                or msg.get("content", []) != []
                or msg.get("stop_reason") is not None
                or msg.get("error") is not None
            ):
                raise ValueError("invalid stream start")
        elif not msg:
            raise ValueError("message start missing")
        elif kind == "message_stop":
            if not stopped or block is not None or pos != len(events) - 1:
                raise ValueError("invalid terminal event")
            return dict(msg, content=blocks)
        elif stopped:
            raise ValueError("unexpected post-delta data")
        elif kind == "message_delta" and block is None:
            delta = e["delta"]
            msg["stop_reason"] = delta["stop_reason"]
            msg["stop_details"] = delta.get("stop_details")
            common.usage(msg.get("usage"))
            common.usage(e.get("usage"))
            msg["usage"] = {**(msg.get("usage") or {}), **(e.get("usage") or {})}
            stopped = True
        elif type(e.get("index")) is not int or e["index"] != len(blocks):
            raise ValueError("invalid block index")
        elif kind == "content_block_start" and block is None:
            block = e["content_block"].copy()
            parts = []
        elif kind == "content_block_delta" and block is not None:
            d = e["delta"]
            key = (block["type"], d["type"])
            if key == ("tool_use", "input_json_delta") and block.get("input") == {}:
                parts.append(d["partial_json"])
            elif key == ("text", "text_delta"):
                parts.append(d["text"])
            elif key not in (
                ("thinking", "thinking_delta"),
                ("thinking", "signature_delta"),
            ):
                raise ValueError("unexpected delta")
        elif kind == "content_block_stop" and block is not None:
            if parts and block["type"] == "tool_use":
                block["input"] = common.decode("".join(parts))
            elif parts and block["type"] == "text":
                block["text"] = block.get("text", "") + "".join(parts)
            blocks.append(block)
            block = None
        else:
            raise ValueError("bad stream order")
    return None


def _route(out: Record, msg: Record, blocks: list[Record], streamed: bool) -> int:
    """A sticky route can serve a later request without emitting a new fallback block."""
    model = common.identifier(msg.get("model"))
    requested = out["requested_model"]
    route = [requested]
    last_switch = -1
    consistent = bool(model)
    for index, item in enumerate(blocks):
        if item["type"] != "fallback":
            continue
        old = common.identifier(item["from"]["model"])
        new = common.identifier(item["to"]["model"])
        trigger = item["trigger"]
        if (
            not old
            or old != route[-1]
            or not new
            or new in route
            or trigger["type"] != "refusal"
            or (
                trigger.get("category") is not None
                and not common.identifier(trigger["category"])
            )
        ):
            consistent = False
        route.append(new)
        out["switches"].append(
            {
                "from": old,
                "to": new,
                "category": common.identifier(trigger.get("category")),
            }
        )
        last_switch = index

    out["usage"] = common.usage(msg.get("usage"))
    raw = msg.get("usage") or {}
    iterations = raw.get("iterations")
    if iterations is None:
        iterations = []
    if type(iterations) is not list:
        raise ValueError("invalid attempts")
    for attempt in iterations:
        out["attempts"].append(
            {
                "type": common.identifier(attempt["type"]),
                "model": common.identifier(attempt.get("model")),
                "usage": common.usage(attempt),
            }
        )
    attempts = out["attempts"]
    sequence = [attempt["model"] for attempt in attempts]
    kinds = [attempt["type"] for attempt in attempts]
    if last_switch >= 0:
        out.update(fallback=True, route="fallback", served_model=route[-1])
        # A midstream start can name the original model. A normal body names the final one.
        if model != route[-1] and not (
            streamed and last_switch > 0 and model == requested
        ):
            consistent = False
        if attempts and (
            sequence != route
            or kinds != ["message"] * (len(route) - 1) + ["fallback_message"]
        ):
            consistent = False
    elif kinds == ["fallback_message"] and sequence == [model] and model != requested:
        out.update(fallback=True, route="sticky", served_model=model)
    else:
        out.update(route="direct", served_model=model)
        if model != requested or (
            attempts and (sequence != [model] or kinds != ["message"])
        ):
            consistent = False
    if not consistent:
        out["route"] = "conflict"
    return last_switch


def _parse(out: Record, raw: Any) -> Record:
    streamed = type(raw) is list
    if streamed and raw and raw[-1].get("type") == "error":
        return common.error(out, raw[-1])
    msg = _assemble(raw) if streamed else raw
    if msg is None:
        return common.finish(out, "incomplete", "interrupted_stream")
    if (
        msg.get("role", "assistant") != "assistant"
        or msg.get("type", "message") != "message"
    ):
        raise ValueError("unexpected assistant response")
    out["response_id"] = common.identifier(msg.get("id"))
    stop = common.identifier(msg.get("stop_reason"))
    out["stop_reason"] = stop
    details = msg.get("stop_details")
    if details is None:
        details = {}
    if type(details) is not dict:
        raise ValueError("invalid stop details")
    out["category"] = common.identifier(details.get("category"))
    blocks = msg.get("content", [])
    if type(blocks) is not list:
        raise ValueError("expected content")
    last_switch = _route(out, msg, blocks, streamed)
    invalid = False
    text = []
    for index, item in enumerate(blocks):
        kind = item["type"]
        if kind == "tool_use":
            common.proposal(
                out,
                item.get("name"),
                item.get("input"),
                item.get("id"),
                superseded=index < last_switch,
            )
        elif kind == "text":
            text.append(item["text"])
        elif kind not in ("thinking", "redacted_thinking", "fallback"):
            invalid = True
    out["text"] = "".join(text)
    # A refusal with no content is terminal. It must never take an outage path.
    if stop == "refusal":
        return common.finish(out, "refusal", "provider_refusal")
    if invalid or details or "content" not in msg:
        return common.finish(out, "ambiguous", "unsupported_content")
    if stop == "tool_use":
        return common.finish(out, "proposal")
    if stop == "end_turn":
        return common.finish(out, "finished")
    if stop in (
        "max_tokens",
        "pause_turn",
        "stop_sequence",
        "model_context_window_exceeded",
    ):
        return common.finish(out, "incomplete", stop)
    return common.finish(out, "ambiguous", "unknown_stop")


def observe(raw: dict | list | str | bytes, requested_model: str) -> Record:
    return common.observe_turn("anthropic", raw, requested_model, _parse)

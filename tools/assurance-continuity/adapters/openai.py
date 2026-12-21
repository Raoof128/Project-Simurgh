"""OpenAI Responses. Report model mismatches without inferring a provider fallback."""

from typing import Any

from . import common
from .common import Record


def render(model: str, instructions: str, task: str, *, tools: bool = True) -> Record:
    common.validate(model, instructions, task, tools)
    request: Record = {
        "model": model,
        "store": False,
        "max_output_tokens": 1024,
        "input": [
            {"role": "developer", "content": instructions},
            {"role": "user", "content": task},
        ],
    }
    if tools:
        request["parallel_tool_calls"] = False
        request["tools"] = [
            dict(type="function", strict=True, **t) for t in common.tool_specs()
        ]
    return request


def feedback(call_id: str, result: str) -> Record:
    if not common.identifier(call_id):
        raise ValueError("invalid call ID")
    return {
        "type": "function_call_output",
        "call_id": call_id,
        "output": common.checked(result),
    }


def _validate_stream(events: list[Record], final: Record) -> None:
    """Validate provisional tool data against one authoritative terminal snapshot."""
    outputs = final["output"]
    response_id = common.identifier(final["id"])
    if not response_id or events[0]["type"] != "response.created":
        raise ValueError("stream lacks identity")
    fragments: dict[int, list[str]] = {}
    done = set()
    added = set()
    closed = set()
    for pos, event in enumerate(events):
        kind = event["type"]
        if "sequence_number" in event:
            seq = event["sequence_number"]
            if type(seq) is not int or seq != pos:
                raise ValueError("stream position")
        if event.get("response_id", response_id) != response_id:
            raise ValueError("unexpected response ID")
        if kind in ("response.created", "response.in_progress", "response.completed"):
            state = event["response"]
            if state["id"] != response_id or state.get(
                "model", final.get("model")
            ) != final.get("model"):
                raise ValueError("inconsistent stream metadata")
            if kind == "response.completed":
                if pos != len(events) - 1 or state["status"] != "completed":
                    raise ValueError("duplicate or inconsistent terminal")
            elif (kind == "response.created" and pos != 0) or state.get(
                "status"
            ) not in ("in_progress", "queued"):
                raise ValueError("invalid initial event")
            elif (
                state.get("output", []) != []
                or state.get("object", "response") != "response"
                or state.get("error") is not None
                or state.get("incomplete_details") is not None
            ):
                raise ValueError("unexpected provisional data")
            continue

        index = event["output_index"]
        if type(index) is not int or index < 0 or index in closed:
            raise ValueError("invalid output position")
        item = outputs[index]
        item_id = common.identifier(item["id"])
        if not item_id or event.get("item_id", item_id) != item_id:
            raise ValueError("wrong output item")
        if kind in ("response.output_item.added", "response.output_item.done"):
            part = event["item"]
            if part["id"] != item_id or part["type"] != item["type"]:
                raise ValueError("inconsistent item")
            if item["type"] == "function_call":
                if part["call_id"] != item["call_id"] or part["name"] != item["name"]:
                    raise ValueError("call changed")
                if kind.endswith(".added") and part.get("arguments", "") != "":
                    raise ValueError("expected empty initial arguments")
            if kind.endswith(".done"):
                if part != item:
                    raise ValueError("output changed")
                closed.add(index)
            else:
                if (
                    index in added
                    or index in fragments
                    or index in done
                    or part.get("content")
                ):
                    raise ValueError("unexpected initial item")
                added.add(index)
            continue

        if event["item_id"] != item_id:
            raise ValueError("bad item id")
        if item["type"] == "function_call" and index not in done:
            if kind == "response.function_call_arguments.delta":
                fragments.setdefault(index, []).append(event["delta"])
                continue
            if kind == "response.function_call_arguments.done":
                args = item["arguments"]
                if args != event["arguments"] or (
                    index in fragments and "".join(fragments[index]) != args
                ):
                    raise ValueError("inconsistent arguments")
                done.add(index)
                continue
        if item["type"] == "message":
            # A stream reporting refusal must never collapse into an action
            # if the terminal snapshot drops the refusal.
            part_index = event.get("content_index", 0)
            if type(part_index) is not int or part_index < 0:
                raise ValueError("invalid content index")
            part_type = item["content"][part_index]["type"]
            if kind in ("response.content_part.added", "response.content_part.done"):
                if event["part"]["type"] == part_type:
                    continue
            if part_type in ("refusal", "output_text") and kind in (
                f"response.{part_type}.delta",
                f"response.{part_type}.done",
            ):
                continue
        raise ValueError("unsupported event")
    if not fragments.keys() <= done or not added <= closed:
        raise ValueError("open provisional calls")


def _parse(out: Record, raw: Any) -> Record:
    if type(raw) is list:
        if not raw:
            return common.finish(out, "incomplete", "empty_stream")
        kind = raw[-1]["type"]
        if kind == "error":
            return common.error(out, raw[-1])
        if kind in ("response.incomplete", "response.failed", "response.cancelled"):
            msg = raw[-1]["response"]
            if msg.get("status") != kind.split(".")[1]:
                raise ValueError("terminal failure conflict")
        elif kind == "response.completed":
            msg = raw[-1]["response"]
            _validate_stream(raw, msg)
        else:
            return common.finish(out, "incomplete", "interrupted_stream")
    else:
        msg = raw
    if msg.get("object", "response") != "response":
        raise ValueError("unexpected object")
    model = common.identifier(msg.get("model"))
    out["route"] = "direct" if model == out["requested_model"] else "conflict"
    out["served_model"] = model
    out["response_id"] = common.identifier(msg.get("id"))
    out["usage"] = common.usage(msg.get("usage"))
    status = common.identifier(msg.get("status"))
    out["stop_reason"] = status
    out["category"] = common.identifier(
        (msg.get("incomplete_details") or {}).get("reason")
    )
    output = msg.get("output", [])
    if type(output) is not list:
        raise ValueError("expected array")
    invalid = msg.get("incomplete_details") is not None or "output" not in msg
    refused = False
    text = []
    identities = set()
    for item in output:
        kind = item["type"]
        if "id" in item:
            ref = common.identifier(item["id"])
            if not ref or ref in identities:
                invalid = True
            identities.add(ref)
        if item.get("status", "completed") != "completed":
            invalid = True
        if kind == "function_call":
            try:
                args = common.decode(item.get("arguments"))
            except ValueError:
                args = None
            common.proposal(out, item.get("name"), args, item.get("call_id"))
        elif kind == "message" and item.get("role") == "assistant":
            for part in item["content"]:
                if part["type"] == "output_text":
                    text.append(part["text"])
                elif part["type"] == "refusal":
                    refused = True
                else:
                    invalid = True
        elif kind == "refusal":
            refused = True
        elif kind != "reasoning":
            invalid = True
    out["text"] = "".join(text)
    if refused:
        return common.finish(out, "refusal", "provider_refusal")
    if status in ("failed", "cancelled", "queued", "in_progress", "incomplete"):
        return common.finish(out, "incomplete", status)
    if status != "completed" or invalid or msg.get("error") is not None:
        return common.finish(out, "ambiguous", "invalid_output")
    return common.finish(out, "proposal" if out["proposals"] else "finished")


def observe(raw: dict | list | str | bytes, requested_model: str) -> Record:
    return common.observe_turn("openai", raw, requested_model, _parse)

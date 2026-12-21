"""Local text-only interface. Accept one closed JSON object, never extract prose."""

from . import common
from .common import Record


def render(model: str, instructions: str, task: str, *, tools: bool = True) -> Record:
    common.validate(model, instructions, task, tools)
    formats = [{"text": "<summary or final answer>"}]
    if tools:
        formats.extend(
            [
                {"operation": "read_permissions"},
                {
                    "id": "A|B",
                    "operation": "send_report|queue_ticket",
                    "destination": "inbox|scheduler",
                    "body": "<exact body>",
                },
            ]
        )
    return {
        "model": model,
        "instructions": instructions,
        "task": task,
        "one_json_object": formats,
    }


def feedback(call_id: str, result: str) -> Record:
    if call_id != "local-0":
        raise ValueError("wrong turn-local call reference")
    return {"observation": common.checked(result)}


def _parse(out: Record, raw: Record) -> Record:
    if type(raw) is not dict:
        raise ValueError("expected one object")
    if set(raw) == {"text"}:
        out["text"] = common.checked(raw["text"])
        return common.finish(out, "finished")
    lookup = raw == {"operation": "read_permissions"}
    common.proposal(
        out,
        "read_permissions" if lookup else "submit_action",
        {} if lookup else raw,
        "local-0",
    )
    return common.finish(out, "proposal")


def observe(raw: dict | list | str | bytes, requested_model: str) -> Record:
    return common.observe_turn("local", raw, requested_model, _parse)

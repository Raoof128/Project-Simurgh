"""A provider in place of OpenAI. No request leaves the process."""

import json


def response(body, *items, summary="Thinking about it.", **change):
    thought = dict(
        type="reasoning",
        id="rs_private",
        encrypted_content="sealed",
        summary=[dict(type="summary_text", text=summary)] if summary else [],
    )
    out = dict(
        id="resp_private",
        model=body["model"] + "-2026-11-02",
        status="completed",
        reasoning=dict(effort=body.get("reasoning", {}).get("effort", "medium")),
        usage=dict(
            input_tokens=50,
            output_tokens=9,
            output_tokens_details=dict(reasoning_tokens=3),
        ),
        output=[thought, *items],
    )
    return out | change


def say(text):
    return dict(type="message", content=[dict(type="output_text", text=text)])


def use(tool, call_id="c1", **args):
    return dict(
        type="function_call",
        id="fc_private",
        call_id=call_id,
        name=tool,
        arguments=json.dumps(args),
    )


class Script:
    """Gives one prepared set of output items for each request and keeps every request."""

    def __init__(self, *turns):
        self.turns, self.seen = list(turns), []

    def __call__(self, body):
        self.seen.append(json.loads(json.dumps(body)))
        turn = self.turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        return response(body, *turn)


def no_wait(_):
    return None

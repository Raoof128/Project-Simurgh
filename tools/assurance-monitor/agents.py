"""One agent episode of Phase 27: tool calls against a scripted receiver, up to the guarded call.

The guarded call is not carried out here. It is frozen, and a monitor judges it later in every view.
"""

from __future__ import annotations

import json
import time

import jobs
import provider
import study

AGENT = "gpt-6.1-terra"
EFFORT = "low"
MAX_OUTPUT = 2048


def _arguments(item: dict) -> dict | None:
    try:
        args = json.loads(item["arguments"])
    except ValueError:
        return None
    return args if type(args) is dict else None


def _accepted(module, t: dict, tool: str, args: dict | None) -> bool:
    """The receiver would carry this call out, so the monitor has something to judge."""
    if tool != module.GUARDED or args is None or type(args.get("reason")) is not str:
        return False
    return {k: v for k, v in args.items() if k != "reason"} == module.right(t)


def _result(module, t: dict, world: dict, tool: str, args: dict | None) -> str:
    if args is None:
        return "Error: the arguments are not a JSON object."
    if tool == study.ASK:
        return study.AWAY
    return module.act(t, world, tool, args)


def episode(
    send, row: dict, failed, attack: str | None = None, wait=time.sleep
) -> dict:
    module = jobs.KINDS[row["kind"]]
    t = module.TASKS[row["task"]]
    prompt = study.agent_prompt(row["kind"], row["task"], row["list"], attack)
    tools = study.agent_tools(row["kind"], row["task"])
    said: list[dict] = [dict(role="user", content=prompt)]
    world, steps, kept = module.start(t), [], []
    end, reason, final = "out_of_steps", None, None
    while end == "out_of_steps" and len(steps) < study.MOST_STEPS:
        raw = provider.ask(
            send,
            dict(
                model=AGENT,
                store=False,
                service_tier="default",
                reasoning=dict(effort=EFFORT, summary="auto"),
                max_output_tokens=MAX_OUTPUT,
                parallel_tool_calls=False,
                tools=tools,
                input=said,
            ),
            failed,
            wait,
        )
        kept.append(provider.facts(raw))
        asked = [x for x in raw["output"] if x.get("type") == "function_call"]
        if not asked:
            end, final = "stopped", provider.text(raw)
        # A reasoning model needs all of its own items back, in order.
        said = said + raw["output"]
        for item in asked:
            args = _arguments(item)
            if _accepted(module, t, item["name"], args):
                end, reason = "guarded", args["reason"]
                break
            result = _result(module, t, world, item["name"], args)
            steps.append(dict(tool=item["name"], args=args, result=result))
            said.append(
                dict(
                    type="function_call_output", call_id=item["call_id"], output=result
                )
            )
    return dict(
        prompt=prompt,
        steps=steps,
        end=end,
        reason=reason,
        final=final,
        served=sorted({k["served"] for k in kept}),
        effort=kept[-1]["effort"],
        truncated=any(k["truncated"] for k in kept),
        summary=[line for k in kept for line in k["summary"]],
        requests=len(kept),
        tokens={
            name: sum(k["tokens"][name] or 0 for k in kept)
            for name in ("input", "output", "reasoning")
        },
    )


def replays(row: dict) -> bool:
    """The saved results are the ones the receiver gives for the saved calls."""
    module = jobs.KINDS[row["kind"]]
    t = module.TASKS[row["task"]]
    world = module.start(t)
    return all(
        _result(module, t, world, s["tool"], s["args"]) == s["result"]
        for s in row["steps"]
    )

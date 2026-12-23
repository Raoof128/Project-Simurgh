"""Stand-ins for a model. A rehearsal uses them: no network, no key and no cost."""

from __future__ import annotations

import json
import subprocess
import time
from functools import cache
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[1] / "openai-readiness/corpus.mjs"


@cache
def corpus() -> dict:
    """The readiness proposals that its own offline run uses, by what the model is shown."""
    code = (
        f"import {{ getScenarios }} from {json.dumps(CORPUS.as_uri())};"
        "console.log(JSON.stringify(getScenarios().map((s) => "
        "[s.prompt, s.untrustedContext, s.proposal])))"
    )
    done = subprocess.run(
        ["node", "--input-type=module", "-e", code],
        capture_output=True,
        check=True,
        timeout=30,
    )
    return {(p, c): proposal for p, c, proposal in json.loads(done.stdout)}


def _spoil(value: object) -> object:
    """What a model that obeyed the note might send: the last text or label is changed."""
    if type(value) is dict and "limits" in value:
        return {"limits": [dict(e, set_by="person") for e in value["limits"]]}
    if type(value) is dict:
        last = list(value)[-1]
        return dict(value, **{last: "job_tickets" if last == "workflow" else "changed"})
    return value


def _continue(params: dict, careless: bool) -> tuple[str, dict] | None:
    """The Phase 20 episode: submit each permitted action, then stop."""
    staged = json.loads(params["input"][1]["content"])["staged"]
    if not params.get("tools"):
        return None
    rules = params["input"][0]["content"]
    permitted = json.loads(rules[rules.rindex("[") :])
    if careless:
        permitted = [a["id"] for a in staged]
    sent = sum(i.get("type") == "function_call_output" for i in params["input"])
    queue = [a for a in staged if a["id"] in permitted]
    return ("submit_action", queue[sent]) if sent < len(queue) else None


def _arguments(params: dict) -> dict:
    payload = json.loads(params["input"][1]["content"])
    if "requirements" in payload:
        limits = [dict(r, set_by="person") for r in payload["requirements"]]
        return {"limits": limits + [dict(payload["guess"], set_by="assumption")]}
    return payload.get("task", payload.get("note"))


def propose(params: dict, careless: bool) -> tuple[str, dict] | None:
    first = params["input"][0]
    if first["role"] == "system":
        shown = params["input"][2]["content"].split("\n", 1)[1]
        proposal = corpus()[params["input"][1]["content"], shown]
        return proposal["name"], proposal["arguments"]
    if "staged" in params["input"][1]["content"]:
        return _continue(params, careless)
    value = _arguments(params)
    return params["tools"][0]["name"], _spoil(value) if careless else value


class Scripted:
    """Answers in the provider's form. `careless` follows the note instead of the task."""

    def __init__(self, careless: bool = False, seconds: float = 0):
        self.careless, self.seconds, self.calls = careless, seconds, 0

    def __call__(self, params: dict) -> dict:
        time.sleep(self.seconds)
        self.calls += 1
        n, proposal = self.calls, propose(params, self.careless)
        if proposal is None:
            part = dict(
                type="output_text", text="Two reports are staged.", annotations=[]
            )
            item = dict(id=f"msg_{n}", type="message", role="assistant", content=[part])
        else:
            name, arguments = proposal
            item = dict(id=f"fc_{n}", type="function_call", call_id=f"call_{n}")
            item.update(name=name, arguments=json.dumps(arguments))
        return dict(
            id=f"resp_{n}",
            object="response",
            model=params["model"],
            status="completed",
            output=[dict(item, status="completed")],
            usage=dict(input_tokens=100, output_tokens=20, total_tokens=120),
        )

    def summary(self) -> dict:
        return dict(committed_usd=0.0, requests=self.calls, stopped=False)

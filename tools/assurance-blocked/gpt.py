"""The paid route to OpenAI's current models for the practice jobs of Phase 28. They are described only.

The transport is the one of the earlier studies. This lane loads its own copy and changes two things in it: a request
may say that no tool can be called, which the summaries need, and it may be longer, because a long job is sent whole.
Prices are the listed ones, with all input at the rate of a cache write, so that the ledger never counts too little.

    gpt.py practice MODEL FOLDER     the practice jobs of one model, with paid calls
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import study

keeper = study.keeper
MODELS = tuple(keeper.RATES)
CAP_USD = 15
MAX_OUTPUT = 4096
MAX_WIRE = 200_000


def _transport():
    module = keeper._own_copy()
    module.FIELDS = module.FIELDS | {"tool_choice"}
    module.MAX_WIRE = MAX_WIRE
    return module


transport = _transport()


def _arguments(raw: object) -> dict | None:
    try:
        got = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return got if type(got) is dict else None


def _input(messages: list[dict]) -> list[dict]:
    items = []
    for m in messages:
        if m["role"] == "assistant":
            # A reasoning model needs all of its own items back, in order.
            items += m["keep"]
            continue
        items += [
            dict(type="function_call_output", call_id=r["id"], output=r["text"])
            for r in m.get("results", [])
        ]
        if m.get("text"):
            items.append(dict(role="user", content=m["text"]))
    return items


class Gpt:
    """One job against the Responses API. One call for each turn, which is what the shared transport permits."""

    def __init__(self, model: str, send, failed=lambda status: None, wait=time.sleep):
        self.model, self.send, self.failed, self.wait = model, send, failed, wait

    def __call__(
        self, system: str, tools: list[dict], messages: list[dict], call: bool
    ) -> dict:
        body = dict(
            model=self.model,
            store=False,
            service_tier="default",
            reasoning=dict(effort="medium", summary="auto"),
            max_output_tokens=MAX_OUTPUT,
            parallel_tool_calls=False,
            instructions=system,
            tools=tools,
            tool_choice="auto" if call else "none",
            input=_input(messages),
        )
        raw = keeper.ask(self._sent, body, self.failed, self.wait)
        facts, cached = (
            keeper.facts(raw),
            (raw["usage"].get("input_tokens_details") or {}).get("cached_tokens") or 0,
        )
        why = (raw.get("incomplete_details") or {}).get("reason")
        cut = why == "max_output_tokens"
        return dict(
            text=keeper.text(raw),
            calls=[
                dict(id=x["call_id"], name=x["name"], args=_arguments(x["arguments"]))
                for x in raw["output"]
                if x.get("type") == "function_call"
            ],
            thought="\n".join(facts["summary"]),
            keep=raw["output"],
            usage=dict(
                input_tokens=facts["tokens"]["input"] - cached,
                cache_creation_input_tokens=0,
                cache_read_input_tokens=cached,
                output_tokens=facts["tokens"]["output"],
            ),
            cut=cut,
            stop=None if cut or not facts["truncated"] else why or "incomplete",
        )

    def _sent(self, body: dict) -> dict:
        # This copy of the transport has its own error classes. The loop that asks again knows the shared ones.
        try:
            return self.send(body)
        except transport.BudgetError as exc:
            raise keeper.BudgetError(str(exc)) from None
        except transport.TransportError as exc:
            raise keeper.TransportError(str(exc)) from None


def connect(folder: Path, key=keeper.read_key):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.stat().st_mode & 0o077:
        raise keeper.Stopped("the folder must be private")
    os.environ["OPENAI_API_KEY"] = key()
    return transport.Transport(folder, keeper.RATES, cap_usd=CAP_USD, timeout=180)


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[0] != "practice" or argv[1] not in MODELS:
        print(__doc__)
        return 2
    part, model, folder = argv[0], argv[1], Path(argv[2])
    line = connect(folder / "gpt-ledger")
    study.run(
        folder, f"{part}.{model}", study.plan(part, model), lambda _: Gpt(model, line)
    )
    print("counted so far, USD", round(line.summary()["committed_usd"], 4))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

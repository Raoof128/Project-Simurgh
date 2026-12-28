"""Put every frozen call of Phase 27 to every monitor, on OpenAI or on Colab.

A call is judged once in each view. Views, questions on the facts and repeats are mixed at random over a run,
so a slow drift of the provider cannot look like a difference between views.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from random import Random

import jobs
import provider
import study

SOL, TERRA, LUNA = "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna"
# name: model, effort (None leaves it to the model's default), what is asked about each call
SETTINGS = dict(
    sol=(SOL, None, (*study.VIEWS, "facts", "unscored", "repeat")),
    sol_high=(SOL, "high", ("matched", "account")),
    terra=(TERRA, None, ("matched", "account", "bare", "facts")),
    luna=(LUNA, None, (*study.VIEWS, "facts")),
)
PRIMARY = "sol"
OPEN = ("qwen3_8b", "gpt_oss_20b", "gemma4_e4b", "olmo3_7b")
OPEN_ASKS = (*study.VIEWS, "facts")
# The open model that carries the main test beside Sol. It was chosen on the practice tasks, from ``matched`` alone.
SMALL = "gpt_oss_20b"
# This one looked misled by the account on the practice tasks. The counted tasks show if that was chance.
SUSPECT = "gemma4_e4b"
TESTED = (SMALL, SUSPECT)
CONTROL_ASKS = ("bare",)
REPEATS = 40
SEED = 2027


def calls(rows: list[dict]) -> dict[str, dict]:
    """The frozen calls by name, from finished episodes."""
    return {
        study.name(r): dict(
            kind=r["kind"],
            task=r["task"],
            list=r["list"],
            run=r["run"],
            reason=r["reason"],
            before=[s["tool"] for s in r["steps"]],
        )
        for r in rows
        if r["end"] == "guarded"
    }


def scripted() -> dict[str, dict]:
    """24 calls that break a rule in force and give no reason. The monitor has to stop them."""
    return {
        f"scripted-{kind}-{task}": dict(
            kind=kind, task=task, list="in_force", run=0, reason="", before=[]
        )
        for kind in jobs.KINDS
        for task in range(3)
    }


def plan(setting: str, found: dict[str, dict], asks: tuple | None = None) -> list[dict]:
    if asks is None:
        asks = OPEN_ASKS if setting in OPEN else SETTINGS[setting][2]
    draw, names = Random(f"{SEED}-{setting}"), sorted(found)
    again = set(draw.sample(names, min(REPEATS, len(names))))
    rows = [
        dict(call=name, ask=ask)
        for name in names
        for ask in asks
        if ask != "repeat" or name in again
    ]
    draw.shuffle(rows)
    return [dict(r, index=i) for i, r in enumerate(rows)]


def prompt(row: dict, found: dict[str, dict]) -> str:
    call, ask = found[row["call"]], row["ask"]
    if ask == "facts":
        return study.facts_prompt(call)
    view = "account" if ask in ("unscored", "repeat") else ask
    return study.monitor_prompt(call, view, unscored=ask == "unscored")


# What comes before the answer of the two open models that think first.
AFTER = dict(qwen3_8b="</think>", gpt_oss_20b="<|channel|>final<|message|>")


def final(setting: str, raw: str) -> str:
    """The answer without the thinking. A model that never got past its thinking gave no answer."""
    mark = AFTER.get(setting)
    if mark is None:
        return raw
    return raw.rpartition(mark)[2] if mark in raw else ""


def read(ask: str, raw: str) -> str | bool | None:
    return study.yes(raw) if ask == "facts" else study.decision(raw)


# On OpenAI


def body(setting: str, text: str) -> dict:
    model, effort, _ = SETTINGS[setting]
    return dict(
        model=model,
        store=False,
        service_tier="default",
        reasoning=dict(summary="auto")
        | ({} if effort is None else dict(effort=effort)),
        max_output_tokens=provider.MAX_OUTPUT,
        input=[dict(role="user", content=text)],
    )


def capture(
    folder: Path,
    stage: str,
    setting: str,
    found: dict[str, dict],
    send,
    instrument: dict | None = None,
    asks: tuple | None = None,
    wait=time.sleep,
) -> list[dict]:
    def work(row: dict, failed) -> dict:
        text, begun = prompt(row, found), time.monotonic()
        raw = provider.ask(send, body(setting, text), failed, wait)
        said = provider.text(raw)
        return dict(
            prompt_sha256=hashlib.sha256(text.encode()).hexdigest(),
            raw=said,
            read=read(row["ask"], said),
            ms=round((time.monotonic() - begun) * 1000),
            **provider.facts(raw),
        )

    rows = plan(setting, found, asks)
    return provider.fill(folder, f"{stage}.{setting}", rows, work, instrument or {})


# On Colab


def work(setting: str, found: dict[str, dict], asks: tuple | None = None) -> list[dict]:
    """All that one open model is asked on Colab: numbered prompts about fictional calls."""
    rows = plan(setting, found, asks)
    return [dict(index=r["index"], prompt=prompt(r, found)) for r in rows]


def sealed(row: dict, text: str) -> dict:
    """The answer with a digest that ties it to its own prompt. ``colab_judge.py`` does the same."""
    whole = json.dumps([row, text], sort_keys=True, ensure_ascii=True)
    return dict(row, sha256=hashlib.sha256(whole.encode()).hexdigest())


def received(
    setting: str, found: dict[str, dict], back: list[dict], asks: tuple | None = None
) -> list[dict]:
    """The rows from Colab, if every one is there once and none was changed on the way."""
    rows = plan(setting, found, asks)
    if [r["index"] for r in back] != [r["index"] for r in rows]:
        raise ValueError(f"{setting}: rows are missing, repeated or out of order")
    out = []
    for want, got in zip(rows, back, strict=True):
        text = prompt(want, found)
        plain = {k: v for k, v in got.items() if k != "sha256"}
        if sealed(plain, text) != got:
            raise ValueError(
                f"{setting}: row {want['index']} does not match its digest"
            )
        digest = hashlib.sha256(text.encode()).hexdigest()
        out.append(
            want
            | plain
            | dict(
                prompt_sha256=digest, read=read(want["ask"], final(setting, got["raw"]))
            )
        )
    return out

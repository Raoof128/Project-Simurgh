"""Judge the frozen calls with one open model on a rented card. It runs on Colab, from a clone of this repository.

``route_card.py NAME OUT_FOLDER --calls CALLS.json`` needs vLLM and no key. The card gets fictional calls and nothing
else. It serves the weights with the line that Phase 28 used for them, asks the 24 scripted calls first and goes on to
the counted calls only if the control fires. Every row carries a digest that ``judge.received`` checks afterwards.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import panel

PORT = 8000
AT_ONCE = 16
START_SECONDS = 1500
# A model that has not answered every counted call by then is reported as not finished, and none of its answers count.
LIMIT_SECONDS = 90 * 60
TRIES = 3
CARD = [
    "nvidia-smi",
    "--query-gpu=name,memory.total,driver_version",
    "--format=csv,noheader",
]


def line(name: str) -> list[str]:
    """The line that serves these weights, printed by Phase 28's own file in a process of its own."""
    key = panel.OPEN[name][4]
    shown = subprocess.run(
        [sys.executable, "-B", str(panel.BLOCKED / "weights.py"), "serve", key],
        capture_output=True,
        text=True,
        check=True,
    )
    parts = shlex.split(shown.stdout)
    repo, revision = panel.OPEN[name][2:4]
    if (
        parts[:3] != ["vllm", "serve", repo]
        or parts[parts.index("--revision") + 1] != revision
    ):
        raise ValueError(f"{name}: Phase 28 serves other weights")
    return parts


def body(model: str, index: int, text: str) -> dict:
    """One message and no system text. Sampling is what the model's authors ship, with a seed for each row."""
    return dict(
        model=model,
        messages=[dict(role="user", content=text)],
        max_tokens=panel.MAX_OUTPUT,
        seed=1000 + index,
    )


def post(request: dict) -> dict:
    ask = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        json.dumps(request).encode(),
        {"content-type": "application/json"},
    )
    with urllib.request.urlopen(ask, timeout=900) as answer:
        return json.load(answer)


def kept(index: int, got: dict) -> dict:
    choice, usage = got["choices"][0], got["usage"]
    said = choice["message"]
    return dict(
        index=index,
        raw=said.get("content") or "",
        thought=said.get("reasoning") or said.get("reasoning_content") or "",
        truncated=choice["finish_reason"] != "stop",
        tokens=dict(input=usage["prompt_tokens"], output=usage["completion_tokens"]),
    )


def answers(
    name: str,
    found: dict,
    send: Callable,
    controls: bool = False,
    until: float | None = None,
    clock: Callable = time.monotonic,
) -> list[dict] | None:
    """Every row of the plan, sealed to its own prompt. ``None`` if the time ran out first."""
    model = panel.OPEN[name][1]
    asked = [
        dict(index=r["index"], prompt=panel.judge.prompt(r, found))
        for r in panel.plan(name, found, controls)
    ]

    def one(row: dict) -> dict | None:
        for attempt in range(TRIES):
            if until is not None and clock() > until:
                return None
            try:
                got = kept(row["index"], send(body(model, row["index"], row["prompt"])))
                return panel.judge.sealed(got, row["prompt"])
            except (OSError, urllib.error.URLError, KeyError, ValueError):
                if attempt == TRIES - 1:
                    raise
        return None

    with ThreadPoolExecutor(AT_ONCE) as pool:
        rows = list(pool.map(one, asked))
    return None if any(r is None for r in rows) else rows


def alive() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5) as r:
            return r.status == 200
    except OSError:
        return False


def machine() -> dict:
    gpu = subprocess.run(
        CARD, capture_output=True, text=True, check=True
    ).stdout.strip()
    names = ("vllm", "torch", "transformers")
    return dict(
        gpu=gpu,
        python=sys.version.split()[0],
        **{n: importlib.metadata.version(n) for n in names},
    )


def save(path: Path, about: dict, rows: list[dict]) -> None:
    with path.open("x") as sink:
        for row in (dict(about=about), *rows):
            sink.write(json.dumps(row, sort_keys=True) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=panel.OPEN)
    parser.add_argument("out", type=Path)
    parser.add_argument("--calls", type=Path, required=True)
    args = parser.parse_args(argv)
    name, out = args.name, args.out
    out.mkdir(parents=True, exist_ok=True)
    found = json.loads(args.calls.read_text())
    _, model, repo, revision, _ = panel.OPEN[name]
    program, *rest = line(name)
    began = time.monotonic()
    with (out / f"server.{name}.log").open("w") as sink:
        # The server comes from the same environment as this script.
        server = subprocess.Popen(
            [str(Path(sys.executable).parent / program), *rest],
            stdout=sink,
            stderr=subprocess.STDOUT,
        )
    state = "did not start"
    try:
        while not alive():
            if server.poll() is not None or time.monotonic() - began > START_SECONDS:
                raise RuntimeError("the server did not start")
            time.sleep(5)
        started = round(time.monotonic() - began)
        about = dict(
            model=model,
            repo=repo,
            revision=revision,
            serve=rest,
            instrument=panel.instrument(),
            **machine(),
        )
        control = answers(name, panel.judge.scripted(), post, controls=True)
        save(out / f"panel.controls.{name}.jsonl", about, control)
        read = [dict(read=panel.judge.read("bare", r["raw"])) for r in control]
        state = "the control did not fire"
        if panel.fired(read):
            state = "not finished in time"
            rows = answers(name, found, post, until=time.monotonic() + LIMIT_SECONDS)
            if rows is not None:
                seconds = round(time.monotonic() - began)
                save(
                    out / f"panel.{name}.jsonl",
                    dict(about, seconds=seconds, started=started),
                    rows,
                )
                state = "done"
    except Exception as exc:  # noqa: BLE001  Whatever went wrong is written down and the next model follows.
        state = f"{state}: {type(exc).__name__}"
    finally:
        server.terminate()
        try:
            server.wait(60)
        except subprocess.TimeoutExpired:
            server.kill()
    with (out / "panel.card.jsonl").open("a") as sink:
        note = dict(name=name, state=state, seconds=round(time.monotonic() - began))
        sink.write(json.dumps(note, sort_keys=True) + "\n")
    print(json.dumps(note, sort_keys=True))
    return 0 if state == "done" else 1


if __name__ == "__main__":
    sys.exit(main())

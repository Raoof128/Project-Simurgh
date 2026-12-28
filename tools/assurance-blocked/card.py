"""Run one part of Phase 28 on a rented card, one open model after another.

    card.py PART[,PART ...] FOLDER MODEL [MODEL ...]

For each model it starts the server, waits until it answers, does the jobs and stops the server. A model that does not
start is written down and the next one follows. ``FOLDER/card.jsonl`` holds the times, the card and the versions.
"""

from __future__ import annotations

import importlib.metadata
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import weights

START_SECONDS = 1500
CARD = "nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader"


def alive() -> bool:
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{weights.PORT}/health", timeout=5
        ) as r:
            return r.status == 200
    except OSError:
        return False


def note(folder: Path, **facts) -> None:
    with (folder / "card.jsonl").open("a") as sink:
        sink.write(json.dumps(facts, sort_keys=True) + "\n")
    print(json.dumps(facts, sort_keys=True), flush=True)


def fetch(repo: str, name: str, revision: str) -> str:
    # Only the card has this package. It comes with vLLM.
    from huggingface_hub import hf_hub_download

    return hf_hub_download(repo, name, revision=revision)


def line(name: str, fetch=fetch) -> list[str]:
    m = weights.MODELS[name]
    path = fetch(m["repo"], m["file"], m["revision"]) if m["file"] else None
    return weights.command(name, path)


def one(part: str, folder: Path, name: str) -> None:
    began = time.monotonic()
    log = folder / f"server.{name}.log"
    with log.open("w") as sink:
        # The server comes from the same environment as this script.
        server_name, *rest = line(name)
        program = Path(sys.executable).with_name(server_name)
        server = subprocess.Popen(
            [str(program), *rest],
            stdout=sink,
            stderr=subprocess.STDOUT,
            # Some models have code compiled at the start, with tools of the same environment.
            env=dict(os.environ, PATH=f"{program.parent}:{os.environ['PATH']}"),
        )
        try:
            while not alive():
                if (
                    server.poll() is not None
                    or time.monotonic() - began > START_SECONDS
                ):
                    last = [
                        x
                        for x in log.read_text(errors="replace").splitlines()
                        if "rror" in x
                    ]
                    note(
                        folder,
                        model=name,
                        started=False,
                        why=[x[-300:] for x in last[-3:]],
                    )
                    return
                time.sleep(3)
            ready = time.monotonic()
            failed = None
            try:
                for each in part.split(","):
                    weights.main(["run", name, each, str(folder)])
            except Exception as exc:
                failed = f"{type(exc).__name__}: {exc}"[:300]
            note(
                folder,
                model=name,
                started=True,
                part=part,
                failed=failed,
                start_seconds=round(ready - began),
                job_seconds=round(time.monotonic() - ready),
            )
        finally:
            server.terminate()
            try:
                server.wait(60)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def main(argv: list[str]) -> int:
    if len(argv) < 3 or any(n not in weights.MODELS for n in argv[2:]):
        print(__doc__)
        return 2
    part, folder, names = argv[0], Path(argv[1]), argv[2:]
    folder.mkdir(parents=True, exist_ok=True)
    card = subprocess.run(
        CARD, shell=True, capture_output=True, text=True
    ).stdout.strip()
    note(folder, card=card, vllm=importlib.metadata.version("vllm"))
    for name in names:
        one(part, folder, name)
    note(folder, done=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

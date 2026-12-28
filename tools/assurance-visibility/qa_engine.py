# SPDX-License-Identifier: AGPL-3.0-or-later
"""One disposable Linux GPU, two sequential, pinned engineering probes.

Stage colab_panel.py beside this file on the host, with the public QA modules.
Download the pinned weights first. No model, prompt, network target or count is
selectable by the evaluated policy. No credentials or third-party APIs.
"""

from contextlib import contextmanager, suppress
from dataclasses import replace
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Callable

import qa_panel
from visibility import encode, require


def get(port: int, route: str) -> bytes:
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", route)
        with conn.getresponse() as reply:
            data = reply.read(4 << 20)
            if reply.status != 200 or len(data) >= 4 << 20:
                raise OSError("Engine not ready")
            return data
    finally:
        conn.close()


def idle(name: str, port: int) -> bool:
    if name == "inkling":
        slots = json.loads(get(port, "/slots"))
        require(len(slots) == 1, "Expected exactly one slot")
        return slots[0]["is_processing"] is False
    metrics = get(port, "/metrics").decode()
    values = re.findall(
        r"^vllm:num_requests_(running|waiting)(?:\{.*?\})? ([\d.e+-]+)$",
        metrics,
        re.MULTILINE,
    )
    require(
        {key for key, _ in values} == {"running", "waiting"}, "Missing queue gauges"
    )
    return all(float(n) == 0 for _, n in values)


def admit(name: str, port: int) -> None:
    for _ in range(40):
        if idle(name, port):
            return
        time.sleep(0.25)
    raise RuntimeError("Outstanding generation")


@contextmanager
def engine(name: str, folder: Path):
    import colab_panel as panel
    from huggingface_hub import hf_hub_download

    require(name in qa_panel.NAMES, "Unexpected engine")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    model = replace(panel.MODELS[name], parallel=1)
    panel.MODELS[name] = model
    program, *args = panel.command(name, port, hf_hub_download)
    if model.file:
        args.extend(["--no-cache-prompt", "--cache-ram", "0", "--slots"])
    else:
        args[args.index("--enable-prefix-caching")] = "--no-enable-prefix-caching"
    exe = Path(sys.executable).with_name(program)
    meta = dict(
        **panel.machine(exe, model),
        repo=model.repo,
        revision=model.revision,
        flags=model.flags,
        context=panel.CONTEXT,
        parallel=model.parallel,
        max_tokens=panel.MAX_TOKENS,
    )
    require(meta["gpu"].startswith("NVIDIA L4,"), "Expected one L4")
    print(name, "starting", meta, flush=True)
    env = dict(os.environ, PATH=f"{exe.parent}:{os.environ['PATH']}")
    proc = subprocess.Popen(
        [str(exe), *args],
        env=env,
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        start = time.monotonic()
        while time.monotonic() - start < 900:
            require(proc.poll() is None, "Engine exited before readiness")
            try:
                get(port, "/health")
                break
            except (OSError, HTTPException):
                time.sleep(2)
        else:
            raise TimeoutError("Engine startup exceeded 900 seconds")
        admit(name, port)
        meta["startup_seconds"] = round(time.monotonic() - start, 3)
        with (folder / f"{name}.json").open("xb") as f:
            f.write(encode(meta))
        print(name, "ready", flush=True)
        yield port
        admit(name, port)
    finally:
        with suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=25)
        except subprocess.TimeoutExpired:
            with suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=10)


def main() -> None:
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
        VLLM_NO_USAGE_STATS="1",
        DO_NOT_TRACK="1",
    )
    from qa_tokens import audit_live

    folder = Path.cwd()
    stop_ns = int(os.environ["QA_STOP_NS"])
    require(0 < stop_ns - time.monotonic_ns() <= 4800 * 10**9, "Invalid budget")
    # Bound initialization and tokenization as well as admission. The runtime
    # owner must independently release the GPU even if this process dies.
    with allowance(stop_ns):
        probe(folder, stop_ns, audit_live)


def _exhausted(_signal, _frame) -> None:
    # Transport code may catch TimeoutError as an ordinary socket fault.
    raise RuntimeError("QA runtime allowance exhausted")


@contextmanager
def allowance(stop_ns: int):
    seconds = (stop_ns - time.monotonic_ns()) / 1e9
    require(seconds > 0, "Time exhausted")
    require(not any(signal.getitimer(signal.ITIMER_REAL)), "Timer already active")
    previous = signal.signal(signal.SIGALRM, _exhausted)
    try:
        signal.setitimer(signal.ITIMER_REAL, seconds)
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def probe(folder: Path, stop_ns: int, audit_live: Callable[[int], dict]) -> None:
    errors = 0
    for name in ("inkling", "granite"):
        require(time.monotonic_ns() < stop_ns, "Time exhausted")
        require(not (folder / f"{name}.jsonl").exists(), "No repeat dispatches")
        with engine(name, folder) as port:
            if name == "inkling":
                tokens = audit_live(port)
                with (folder / "tokens.json").open("xb") as f:
                    f.write(encode(tokens))
                print("token check", tokens["matched_contexts"], flush=True)
            errors = qa_panel.exercise(
                name,
                port,
                folder,
                admit=lambda: admit(name, port),
                stop_ns=stop_ns,
                errors=errors,
            )
    print("complete", flush=True)


if __name__ == "__main__":
    main()

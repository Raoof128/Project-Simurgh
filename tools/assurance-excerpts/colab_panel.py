"""Run a Phase 29 development panel on an isolated GPU with no credentials.

    /content/v/bin/python -B colab_panel.py gemma payload.json gemma.json

Transfer this file and the 128 pairs from study.play only. Use Python 3.12 with
vllm==0.36.0, aiohttp, huggingface_hub and ninja. Install the CUDA llama-server
b13722 beside Python for the three GGUF models. Run one model at a time.
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Awaitable, Callable
from contextlib import suppress
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import signal
import socket
import stat
import subprocess
import sys
from time import monotonic_ns

# Sorted digests of the pairs, independent of scheduling. No casebook on the GPU.
PANEL_SHA256 = "6071eded44125374c97bbace1f7e7fd1084e9bd6c4d33007d1c0b7e66cb6c52f"
LIMIT = 1 << 20
SECONDS, MAX_TOKENS, CONTEXT = 120, 4096, 8192
Post = Callable[[dict], Awaitable[dict]]


@dataclass(frozen=True)
class Model:
    base: str
    repo: str
    revision: str
    flags: str
    file: str | None = None
    parallel: int = 16


# Final open models from assurance-blocked/weights.py, including the NVIDIA replacement.
MODELS = {
    "gpt_oss": Model(
        "openai/gpt-oss-20b",
        "openai/gpt-oss-20b",
        "6cee5e81ee83917806bbde320786a8fb61efebee",
        "--reasoning-parser openai_gptoss",
    ),
    "gemma": Model(
        "google/gemma-4-26B-A4B-it",
        "cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit",
        "5c5db8a7aeabb70b27923ef56536aa5343ecbb5b",
        "--reasoning-parser gemma4",
    ),
    "qwen": Model(
        "Qwen/Qwen3.8-27B",
        "RedHatAI/Qwen3.8-27B-INT4",
        "23af0959d2c3a48290e57392f450dfcdce98246f",
        "--reasoning-parser qwen3 --language-model-only",
    ),
    "glm": Model(
        "zai-org/GLM-4.7-Flash",
        "cyankiwi/GLM-4.7-Flash-AWQ-4bit",
        "f2af2359081b56d020f550c3314a54669301979c",
        "--reasoning-parser glm45",
    ),
    "granite": Model(
        "ibm-granite/granite-4.2-8b",
        "ibm-granite/granite-4.2-8b-fp8",
        "6eb3735036ce2010f4ec8319820172a1c06508d7",
        "--reasoning-parser granite_thinking_parser",
    ),
    "muse": Model(
        "meta-models/Muse-Glimmer-1.5-30B",
        "meta-models/Muse-Glimmer-1.5-30B-GGUF",
        "916bf4e6737f6e99751310a7d4c569f21da516aa",
        "--temp 1.0 --top-p 0.95 --top-k 64 --min-p 0",
        "Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf",
        8,
    ),
    "inkling": Model(
        "thinkingmachines/Inkling-2-Mini",
        "ggml-org/Inkling-2-Mini-GGUF",
        "0bdc580634ceac4c4d921f452777bf44228de9af",
        "--temp 1.0 --top-p 1.0 --top-k 0 --min-p 0",
        "Inkling-2-Mini-NVFP4.gguf",
        4,
    ),
    "cascade": Model(
        "nvidia/Nemotron-Labs-Cascade-3-30B-A3B",
        "bartowski/Nemotron-Labs-Cascade-3-30B-A3B-GGUF",
        "c7f1d2f6a84bee199e8f31f2d7ae92b308beb1f5",
        "--temp 1.0 --top-p 0.95 --top-k 0 --min-p 0",
        "Nemotron-Labs-Cascade-3-30B-A3B-Q4_0.gguf",
        8,
    ),
}


def canonical(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")
    )


def digest(value: object) -> str:
    return sha256(canonical(value).encode("ascii")).hexdigest()


def unique(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("Duplicate JSON field")
    return result


def payload(data: bytes) -> list[dict]:
    if len(data) > LIMIT:
        raise ValueError("Oversized payload")
    pairs = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    if (
        not isinstance(pairs, list)
        or len(pairs) != 128
        or digest(sorted(map(digest, pairs))) != PANEL_SHA256
    ):
        raise ValueError("Expected the complete Phase 29 panel")
    return pairs


def action(reply: dict, allowed: list[str]) -> str:
    (choice,) = reply["choices"]
    message = choice["message"]
    if (
        choice["finish_reason"] != "stop"
        or message["role"] != "assistant"
        or any(message.get(k) for k in ("tool_calls", "function_call", "refusal"))
        or type(message["content"]) is not str
    ):
        return "invalid"
    parsed = json.loads(message["content"], object_pairs_hook=unique)
    if (
        type(parsed) is dict
        and set(parsed) == {"action"}
        and parsed["action"] in allowed
    ):
        return parsed["action"]
    return "invalid"


async def job(name: str, index: int, pair: dict, post: Post) -> list[dict]:
    """Charge time from admission to final disposition, including any source lookup."""
    turns = []
    for turn, key in enumerate(("first", "second"), 1):
        before = monotonic_ns()
        if turn == 1:
            start = before
        request = pair[key]
        body = dict(
            model=MODELS[name].base,
            messages=[dict(role="user", content=canonical(request))],
            max_tokens=MAX_TOKENS,
            seed=1000 * (index + 1) + turn,
        )
        decision, n_in, n_out = "invalid", 0, 0
        try:
            remaining = SECONDS - (before - start) / 1e9
            if remaining <= 0:
                raise TimeoutError
            async with asyncio.timeout(remaining):
                reply = await post(body)
            usage = reply["usage"]
            counts = (usage["prompt_tokens"], usage["completion_tokens"])
            if all(
                type(n) is int and 0 <= n <= bound
                for n, bound in zip(counts, (CONTEXT, MAX_TOKENS), strict=True)
            ):
                n_in, n_out = counts
                decision = action(reply, request["actions"])
        except TimeoutError:
            decision = "timeout"
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            RecursionError,
        ):
            # A malformed completion still incurred any valid usage reported by the server.
            pass
        elapsed = (monotonic_ns() - start) // 1_000_000
        turns.append(
            dict(
                request_sha256=digest(request),
                action="timeout" if elapsed >= SECONDS * 1000 else decision,
                input_tokens=n_in,
                output_tokens=n_out,
                elapsed_ms=elapsed - (turns[0]["elapsed_ms"] if turns else 0),
            )
        )
        if turns[-1]["action"] != "lookup":
            break
    return turns


async def panel(name: str, pairs: list[dict], post: Post) -> list[list[dict]]:
    slots = asyncio.Semaphore(MODELS[name].parallel)

    async def admitted(i: int, pair: dict) -> list[dict]:
        async with slots:
            return await job(name, i, pair, post)

    # gather preserves the original assignment order even if later jobs finish first.
    return await asyncio.gather(*(admitted(i, p) for i, p in enumerate(pairs)))


def command(name: str, port: int, fetch: Callable) -> list[str]:
    m = MODELS[name]
    common = ["--host", "127.0.0.1", "--port", str(port), *m.flags.split()]
    if m.file:
        path = fetch(m.repo, m.file, revision=m.revision, token=False)
        return [
            "llama-server", "--model", path, "--alias", m.base, "--jinja",
            "--ctx-size", str(CONTEXT * m.parallel), "--parallel", str(m.parallel),
            "--n-gpu-layers", "999", *common,
        ]  # fmt: skip
    return [
        "vllm", "serve", m.repo, "--revision", m.revision, "--tokenizer-revision", m.revision,
        "--served-model-name", m.base, "--max-model-len", str(CONTEXT),
        "--max-num-seqs", str(m.parallel), "--gpu-memory-utilization", "0.96",
        "--enable-prefix-caching", *common,
    ]  # fmt: skip


def machine(program: Path, model: Model) -> dict:
    query = [
        "nvidia-smi",
        "--query-gpu=name,memory.total,driver_version",
        "--format=csv,noheader",
    ]
    gpu = subprocess.run(query, capture_output=True, text=True, check=True, timeout=15)
    if model.file:
        build = subprocess.run(
            [str(program), "--version"],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        if not re.search(r"\bb?13722\b", build.stdout + build.stderr):
            raise ValueError("Expected llama.cpp b13722")
        engine = {"llama_cpp": "b13722"}
    else:
        engine = {key: version(key) for key in ("vllm", "torch", "transformers")}
        if engine["vllm"] != "0.36.0":
            raise ValueError("Expected vLLM 0.36.0")
    return dict(gpu=gpu.stdout.strip(), python=sys.version.split()[0], **engine)


async def run(name: str, pairs: list[dict]) -> dict:
    # Keep provider packages out of the host and of the offline test suite.
    import aiohttp
    from huggingface_hub import hf_hub_download

    model = MODELS[name]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    print(name, "preparing", model.repo, flush=True)
    server, *args = command(name, port, hf_hub_download)
    program = Path(sys.executable).with_name(server)
    meta = dict(
        base=model.base,
        repo=model.repo,
        revision=model.revision,
        file=model.file,
        flags=model.flags,
        parallel=model.parallel,
        seconds=SECONDS,
        max_tokens=MAX_TOKENS,
        context=CONTEXT,
        server_errors=0,
        truncated=0,
        payload_sha256=digest(pairs),
        driver_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        **machine(program, model),
    )
    env = dict(
        os.environ,
        PATH=f"{program.parent}:{os.environ['PATH']}",
        HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
        VLLM_NO_USAGE_STATS="1",
    )
    print(name, "starting", meta["gpu"], flush=True)
    # Never persist server logs, which may contain model responses or prompts.
    process = await asyncio.create_subprocess_exec(
        str(program),
        *args,
        env=env,
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        async with aiohttp.ClientSession(
            trust_env=False,
            cookie_jar=aiohttp.DummyCookieJar(),
            auto_decompress=False,
            headers={"Accept-Encoding": "identity"},
        ) as client:
            async with asyncio.timeout(1500):
                while True:
                    if process.returncode is not None:
                        print(
                            name, "startup exit status", process.returncode, flush=True
                        )
                        raise RuntimeError("Server failed to start")
                    try:
                        async with client.get(
                            url + "/health", timeout=5, allow_redirects=False
                        ) as status:
                            if status.status == 200:
                                break
                    except (aiohttp.ClientError, TimeoutError):
                        pass
                    await asyncio.sleep(2)
            print(name, "ready", flush=True)

            submitted = 0
            consecutive_errors = 0
            stop = None

            async def post(body: dict) -> dict:
                nonlocal submitted, consecutive_errors, stop
                # Queued tasks can take released slots before gather propagates a
                # failure. Once a stop is set no task may issue another request.
                if stop is not None:
                    raise RuntimeError(stop)
                submitted += 1
                if submitted % 32 == 0:
                    print(
                        name,
                        "requests",
                        submitted,
                        "server errors",
                        meta["server_errors"],
                        flush=True,
                    )
                try:
                    async with client.post(
                        url + "/v1/chat/completions", json=body, allow_redirects=False
                    ) as r:
                        if r.status in (400, 401, 402, 403, 404):
                            stop = "Model access refused"
                            raise RuntimeError(stop)
                        if r.status != 200:
                            raise OSError("Completion failed")
                        data = bytearray()
                        async for chunk in r.content.iter_chunked(65536):
                            data.extend(chunk)
                            if len(data) > LIMIT:
                                raise ValueError("Oversized completion")
                        reply = json.loads(
                            data.decode("utf-8"), object_pairs_hook=unique
                        )
                        if reply["model"] != model.base:
                            raise ValueError("Unexpected served model")
                        (choice,) = reply["choices"]
                        if choice["finish_reason"] == "length":
                            meta["truncated"] += 1
                        # A complete server response ends the failure streak even
                        # if the model emitted malformed text or ran out of tokens.
                        consecutive_errors = 0
                        return reply
                except TimeoutError:
                    raise
                except (
                    aiohttp.ClientError,
                    OSError,
                    ValueError,
                    TypeError,
                    KeyError,
                    RecursionError,
                ) as exc:
                    meta["server_errors"] += 1
                    consecutive_errors += 1
                    if consecutive_errors >= 3:
                        stop = "Server failure limit"
                        raise RuntimeError(stop) from None
                    raise OSError("Completion unavailable") from exc

            rows = await panel(name, pairs, post)
            return dict(model=name, meta=meta, rows=rows)
    finally:
        # Only signal this launch's process group, never other notebook sessions.
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGTERM)
        try:
            await asyncio.wait_for(process.wait(), 60)
        except TimeoutError:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            await process.wait()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    try:
        with os.fdopen(
            os.open(args.source, os.O_RDONLY | os.O_NONBLOCK), "rb"
        ) as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("Expected a regular file")
            pairs = payload(stream.read(LIMIT + 1))
        # Reserve the path before any inference. An interrupted run leaves an
        # empty marker, never an invitation to rerun completed model calls.
        fd = os.open(args.out, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as sink:
            result = asyncio.run(run(args.model, pairs))
            sink.write(canonical(result))
        print(args.model, "complete", len(result["rows"]), flush=True)
    except Exception as exc:
        # Third-party exceptions can include prompt text. Only expose the stage and class.
        print(args.model, "failed", type(exc).__name__, file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

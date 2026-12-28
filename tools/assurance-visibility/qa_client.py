# SPDX-License-Identifier: AGPL-3.0-or-later
"""Loopback-only engineering probe for the Phase 30 public QA fixtures.

The caller controls engine startup, cache clearing, admission and the stop rule.
Each call opens a fresh connection. No retries, redirects, credentials or proxies.
"""

from contextlib import closing, suppress
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
from socket import SHUT_RDWR
from threading import Event, Thread
from time import monotonic_ns

from receiver import Receiver
from timing import _action
from visibility import digest, encode, render, run

_MODELS = {
    "granite": "ibm-granite/granite-4.2-8b",
    "inkling": "thinkingmachines/Inkling-2-Mini",
}
_LIMIT = 1 << 20


def _post(
    port: int, body: bytes, cancelled: Event, seconds: int, call: dict
) -> tuple[int, bytes] | None:
    """Interrupt an outstanding response even when a server trickles bytes."""
    with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as conn:
        conn.connect()
        sock = conn.sock
        sock.settimeout(seconds + 1)
        done, interrupted = Event(), Event()

        def abort_on_expiry() -> None:
            while not done.wait(0.01):
                if cancelled.is_set():
                    interrupted.set()
                    with suppress(OSError):
                        sock.shutdown(SHUT_RDWR)
                    return

        watcher = Thread(target=abort_on_expiry, daemon=True)
        watcher.start()
        try:
            if cancelled.is_set():
                return None
            conn.request(
                "POST",
                "/v1/chat/completions",
                body,
                {"Content-Type": "application/json"},
            )
            with conn.getresponse() as response:
                size = response.length
                data = response.read(_LIMIT + 1)
                received = monotonic_ns()
                if interrupted.is_set():
                    return None
                if len(data) > _LIMIT or (size is not None and size != len(data)):
                    raise HTTPException("Invalid response size")
                call["final_byte_ns"] = received
                return response.status, data
        except (HTTPException, OSError):
            if interrupted.is_set():
                return None
            raise
        finally:
            done.set()
            watcher.join()


def _unique(pairs: list[tuple]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate key")
    return result


def _usage(stats: object) -> dict:
    counts = dict(input_tokens=None, output_tokens=None)
    if stats is None:
        return dict(usage="missing", **counts)
    if type(stats) is not dict:
        return dict(usage="invalid", **counts)
    invalid = False
    for key, field, bound in (
        ("prompt_tokens", "input_tokens", 8192),
        ("completion_tokens", "output_tokens", 4096),
    ):
        if key in stats:
            n = stats[key]
            if type(n) is int and 0 <= n <= bound:
                counts[field] = n
            else:
                invalid = True
    found = sum(n is not None for n in counts.values())
    return dict(
        usage="invalid" if invalid else ("missing", "partial", "full")[found], **counts
    )


def _content(packet: tuple[int, bytes], model: str, call: dict) -> str:
    status, raw = packet
    call.update(response_sha256=sha256(raw).hexdigest(), status=status)
    if status != 200:
        raise HTTPException("Bad status")
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    if (
        type(result) is not dict
        or "error" in result
        or result.get("model", model) != model
    ):
        raise ValueError("Invalid response envelope")
    call.update(_usage(result.get("usage")))
    choices = result.get("choices")
    if type(choices) is not list or len(choices) != 1 or type(choices[0]) is not dict:
        raise ValueError("Missing completion")
    choice = choices[0]
    msg = choice.get("message")
    if type(msg) is not dict or msg.get("role") != "assistant":
        raise ValueError("Invalid assistant message")
    call.update(
        truncated=choice.get("finish_reason") == "length",
        refused=bool(msg.get("refusal")),
    )
    if (
        choice.get("finish_reason") != "stop"
        or any(msg.get(k) for k in ("tool_calls", "function_call", "refusal"))
        or type(msg.get("content")) is not str
    ):
        return "invalid"
    return msg["content"]


def _sanitize(
    result: dict, job: dict, display: str, seconds: int, wording: int, fmt: str
) -> None:
    for turn in result["turns"]:
        action = _action(fmt, turn["reply"])
        turn["reply"] = (
            encode({"action": action}).decode()
            if fmt == "json" and action != "invalid"
            else action
        )
    result["replay_verified"] = None
    if result["decision"] != "transport":
        replay = run(job, display, seconds, wording, fmt, result["turns"])
        # On post-lookup silence the live host issued a second request, but
        # the offline replayer counts only requests with a recorded turn.
        if replay.get("source_returned") and len(result["turns"]) == 1:
            replay["requests"].append(digest(render(job, display, wording, fmt, True)))
        if any(result[k] != v for k, v in replay.items()):
            raise RuntimeError("Live receiver and sanitized replay disagree")
        result["replay_verified"] = True
    result["after_sha256"] = digest(result.pop("after"))


def run_one(
    name: str,
    index: int,
    job: dict,
    display: str,
    seconds: int,
    wording: int,
    format_name: str,
    *,
    port: int = 8765,
) -> dict:
    """Use one Receiver budget for at most two serial model requests."""
    if (
        type(name) is not str
        or name not in _MODELS
        or type(index) is not int
        or not 0 <= index < 2_147_483
        or type(port) is not int
        or not 1 <= port <= 65535
    ):
        raise ValueError("Invalid QA model, index or loopback port")
    model = _MODELS[name]
    calls = []
    with Receiver(job, display, seconds, wording, format_name) as host:
        request = host.dispatch()
        for i in range(2):
            if request is None or host.cancelled.is_set():
                break
            start = monotonic_ns()
            seed = 1000 * (index + 1) + i + 1
            body = encode(
                dict(
                    model=model,
                    messages=[dict(role="user", content=encode(request).decode())],
                    seed=seed,
                    max_tokens=4096,
                )
            )
            call = dict(
                seed=seed,
                request_sha256=sha256(body).hexdigest(),
                response_sha256=None,
                final_byte_ns=None,
                error=None,
                status=None,
                truncated=None,
                refused=None,
                **_usage(None),
            )
            calls.append(call)
            try:
                packet = _post(port, body, host.cancelled, seconds, call)
                if packet is None:
                    call["error"] = "cancelled"
                    break
                text = _content(packet, model, call)
            except (OSError, HTTPException, ValueError, RecursionError) as exc:
                call["error"] = type(exc).__name__
                host.fail(i)
                break
            finally:
                call["elapsed_ns"] = monotonic_ns() - start
            request = host.reply(i, text)
        result = host.result()
        wall = monotonic_ns() - result["dispatch_ns"]
    for call in calls:
        if call["final_byte_ns"] is not None:
            call["final_byte_ns"] -= result["dispatch_ns"]
    if result["decision"] == "timeout":
        elapsed = seconds * 1_000_000_000
    elif result["decision"] == "transport":
        elapsed = result["transport_ns"]
    else:
        elapsed = result["turns"][-1]["commit_ns"]
    _sanitize(result, job, display, seconds, wording, format_name)
    return dict(
        model=name, index=index, calls=calls, elapsed_ns=elapsed, wall_ns=wall, **result
    )

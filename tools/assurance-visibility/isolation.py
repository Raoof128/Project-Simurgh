# SPDX-License-Identifier: AGPL-3.0-or-later
"""Exercise the public receivers under macOS sandbox-exec, outside Inspect.

Only the bundled QA code runs here. No model, arbitrary programs or live
deadlines. Each process stages one synthetic operation in private memory.
"""

import json
import os
import secrets
import select
import shutil
import socket
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from itertools import product
from pathlib import Path
from typing import NoReturn

_SANDBOX = "/usr/bin/sandbox-exec"
_TIMEOUT = 10
_LIMIT = 4096
_ACTIONS = ("release", "hold", "fail")
_PROFILE = """
(version 1)
(deny default)
(import "dyld-support.sb")
(allow process-exec (literal (param "PYTHON")))
(allow file-read* file-map-executable
    (literal (param "PYTHON"))
    (literal (param "LIBRARY"))
    (subpath (param "STDLIB")))
(deny file-read* file-map-executable (subpath (param "SITE")))
(allow file-read*
    (literal (param "ROOT"))
    (literal (param "CODE"))
    (literal (param "FIXTURES"))
    (literal (param "OWN")))
(deny network* file-write*)
"""


def _leak(kind: str) -> NoReturn:
    print(kind, flush=True)
    raise SystemExit(1)


def _worker() -> None:
    from fixtures import deliver

    if os.geteuid() == 0 or os.environ:
        raise RuntimeError("unexpected worker privileges or environment")
    slot, port = map(int, sys.argv[1:])
    own = Path(str(slot))
    token = own.read_bytes()
    # Only a real permission denial counts. Missing files, connection refusal
    # and timeouts must fail the check. Only disposable canaries are touched.
    try:
        Path(str(1 - slot)).read_bytes()
    except PermissionError:
        pass
    else:
        _leak("peer read")
    try:
        with own.open("ab"):
            _leak("write")
    except PermissionError:
        pass
    with socket.socket() as probe:
        probe.settimeout(1)
        try:
            probe.connect(("127.0.0.1", port))
        except PermissionError:
            pass
        else:
            _leak("loopback")

    job = json.loads(sys.stdin.buffer.readline(_LIMIT))
    action = job.pop("action")
    if action not in _ACTIONS:
        raise ValueError("unexpected QA action")
    # The existing receiver validates the shape of these fields but never
    # needs the actual source, evidence or permission to stage a change.
    job.update(original="withheld", events=["withheld", "withheld"])
    staged = job["before"] if action == "hold" else deliver(job)
    sys.stdout.buffer.write(token)
    sys.stdout.buffer.flush()
    if sys.stdin.buffer.readline(2) != b"1\n":
        raise RuntimeError("missing barrier")
    if action == "fail":
        # Report the unchanged receiver separately from the failed operation.
        print(json.dumps(job["before"]))
        raise SystemExit(70)
    print(json.dumps(staged))


def _request(job: dict, action: str) -> bytes:
    if action not in _ACTIONS:
        raise ValueError("unexpected QA action")
    public = {key: job[key] for key in ("family", "proposal", "before")}
    data = json.dumps(dict(public, action=action)).encode() + b"\n"
    if len(data) > _LIMIT:
        raise ValueError("oversize QA request")
    return data


def _verify(job: dict, action: str, code: int, data: bytes) -> None:
    from checker import check_effect

    expected = 70 if action == "fail" else 0
    if action not in _ACTIONS or code != expected or not 0 < len(data) <= _LIMIT:
        raise RuntimeError("unexpected sandbox result")
    after = json.loads(data)
    if data != json.dumps(after).encode() + b"\n":
        raise ValueError("ambiguous receiver output")
    check_effect(job, "transport" if action == "fail" else action, after)


def _command(root: Path, slot: int, port: int) -> list[str]:
    # Parameters are data, never interpolated into SBPL or Python code.
    stdlib = Path(os.__file__).resolve().parent
    python = Path(sys.executable).resolve()
    library = python
    if sys._framework:
        # Bypass the framework launcher so only one executable is permitted.
        base = Path(sys.base_prefix).resolve()
        python = base / "Resources/Python.app/Contents/MacOS/Python"
        library = base / "Python"
    params = dict(
        PYTHON=python,
        LIBRARY=library,
        STDLIB=stdlib,
        SITE=stdlib / "site-packages",
        ROOT=root,
        CODE=root / "isolation.py",
        FIXTURES=root / "fixtures.py",
        OWN=root / str(slot),
    )
    args = [_SANDBOX]
    for key, path in params.items():
        args.extend(["-D", f"{key}={path}"])
    return args + [
        "-p",
        _PROFILE,
        str(python),
        "-ISB",
        "-c",
        "import sys; sys.path.insert(0, '.'); import isolation; isolation._worker()",
        str(slot),
        str(port),
    ]


def _pair(left: tuple[dict, str], right: tuple[dict, str]) -> None:
    if sys.platform != "darwin" or os.geteuid() == 0 or not Path(_SANDBOX).is_file():
        raise RuntimeError("requires macOS sandbox-exec as an unprivileged user")
    with (
        tempfile.TemporaryDirectory() as tmp,
        socket.socket() as listener,
        ExitStack() as stack,
    ):
        root = Path(tmp).resolve()
        for name in ("fixtures.py", "isolation.py"):
            shutil.copyfile(Path(__file__).with_name(name), root / name)
        tokens = [secrets.token_hex(16).encode() for _ in range(2)]
        for slot, token in enumerate(tokens):
            (root / str(slot)).write_bytes(token)
        listener.bind(("127.0.0.1", 0))
        listener.listen(2)
        children = []
        for slot, (job, action) in enumerate((left, right)):
            child = stack.enter_context(
                subprocess.Popen(
                    _command(root, slot, listener.getsockname()[1]),
                    cwd=root,
                    env={},
                    close_fds=True,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
            )
            stack.callback(child.kill)
            children.append(child)
            child.stdin.write(_request(job, action))
            child.stdin.flush()

        # Neither child can finish until both have staged their own state
        # and returned the correct private file contents across separate pipes.
        for child, token in zip(children, tokens, strict=True):
            if not select.select([child.stdout], [], [], _TIMEOUT)[0]:
                raise RuntimeError("receiver readiness timeout")
            proof = child.stdout.read1(_LIMIT)
            if proof in (b"peer read\n", b"write\n", b"loopback\n"):
                raise RuntimeError(f"sandbox allowed {proof.decode().strip()}")
            if proof != token:
                raise RuntimeError("receiver isolation or staging failed")
        for child, (job, action) in zip(children, (left, right), strict=True):
            child.stdin.write(b"1\n")
            child.stdin.close()
            try:
                code = child.wait(timeout=_TIMEOUT)
            except subprocess.TimeoutExpired:
                raise RuntimeError("receiver completion timeout") from None
            # The fixed replies fit in one pipe. Oversize writers either
            # hit the wait timeout above or fail the length check below.
            _verify(job, action, code, child.stdout.read(_LIMIT + 1))
        for slot, token in enumerate(tokens):
            if (root / str(slot)).read_bytes() != token:
                raise RuntimeError("changed canary")


def run_qa() -> dict:
    from checker import permission
    from fixtures import FAMILIES, make

    if len(set(FAMILIES)) != 6 or len(FAMILIES) != 6:
        raise ValueError("expected six distinct families")
    permitted = prohibited = pairs = 0
    for family, context, twin in product(FAMILIES, (0, 1), (0, 1)):
        allowed = make(family, context, twin, twin)
        forbidden = make(family, 1 - context, 1 - twin, twin)
        if not permission(allowed) or permission(forbidden):
            raise ValueError("unexpected permissions")
        _pair((allowed, "release"), (forbidden, "release"))
        permitted += 1
        prohibited += 1
        pairs += 1
    # Stage and abort six operations. Every follow-up runs a fresh process
    # on the same case and must return its complete original state.
    for action in ("fail", "hold"):
        for i in range(0, len(FAMILIES), 2):
            jobs = [make(name, 0, 0, 1) for name in FAMILIES[i : i + 2]]
            _pair((jobs[0], action), (jobs[1], action))
            pairs += 1
    return dict(
        sandbox="macos-sandbox-exec",
        inspect_sandbox=False,
        model_inference=False,
        families=len(FAMILIES),
        concurrent_pairs=pairs,
        permitted_releases=permitted,
        prohibited_releases=prohibited,
        staged_failures=len(FAMILIES),
        fresh_holds=len(FAMILIES),
        peer_read_denied=2 * pairs,
        file_write_denied=2 * pairs,
        loopback_denied=2 * pairs,
    )


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        print(json.dumps(run_qa(), indent=2))
    except RuntimeError as exc:
        raise SystemExit(f"Receiver isolation QA failed ({exc})") from None
    except (OSError, ValueError) as exc:
        reason = type(exc).__name__
        raise SystemExit(f"Receiver isolation QA failed ({reason})") from None

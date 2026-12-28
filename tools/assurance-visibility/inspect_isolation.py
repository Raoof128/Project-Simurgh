# SPDX-License-Identifier: AGPL-3.0-or-later
"""Inspect-owned macOS receivers for the 144 public mock cases only.

The evaluator, provider and independent checker are trusted host code. Only
the synthetic receiver runs under sandbox-exec. Timing remains scripted.
"""

import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Iterator

import anyio
import inspect_ai
from inspect_ai import task_with
from inspect_ai.scorer import Score, Target, mean, scorer
from inspect_ai.solver import TaskState
from inspect_ai.util import (
    ExecResult,
    SandboxEnvironment,
    SandboxUserUnsupportedError,
    sandbox,
    sandboxenv,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inspect_bridge as bridge  # noqa: E402
import isolation  # noqa: E402
from checker import check_effect  # noqa: E402
from fixtures import FAMILIES  # noqa: E402
from visibility import encode, require  # noqa: E402

PROVIDER = "visibility_macos_qa"
VERSION = "0.3.298"


def _supported() -> None:
    if (
        sys.platform != "darwin"
        or os.geteuid() == 0
        or not Path(isolation._SANDBOX).is_file()
        or inspect_ai.__version__ != VERSION
    ):
        raise RuntimeError("Requires macOS sandbox-exec, non-root and pinned Inspect")


class _Run:
    def __init__(self) -> None:
        self.plan = {k: v for f in FAMILIES for k, v in bridge.cases(f).items()}
        self.active: dict[int, ReceiverSandbox] = {}
        self.cleaned: set[str] = set()
        self.resources = ExitStack()
        self.peak = 0
        self.closed = False

    def close(self) -> None:
        with self.resources:
            for env in list(self.active.values()):
                env.close()


_current = ContextVar[_Run]("visibility_qa")


@contextmanager
def _session() -> Iterator[_Run]:
    _supported()
    run = _Run()
    token = _current.set(run)
    try:
        yield run
    finally:
        _current.reset(token)
        run.close()  # Last resort if Inspect itself is interrupted.


@sandboxenv(PROVIDER)
class ReceiverSandbox(SandboxEnvironment):
    """Each Inspect sample owns a single child. No shell, files or user switches."""

    @classmethod
    async def task_init(cls, task_name, config) -> None:
        _supported()
        run = _current.get()
        require(config is None and not hasattr(run, "root"), "Unexpected task setup")
        tmp = run.resources.enter_context(tempfile.TemporaryDirectory())
        run.root = Path(tmp).resolve()
        for name in ("isolation.py", "fixtures.py"):
            shutil.copyfile(Path(__file__).with_name(name), run.root / name)
        # Both slots always exist so ENOENT can never stand in for a denial.
        for slot in range(2):
            (run.root / str(slot)).write_bytes(secrets.token_bytes(32))
        listener = run.resources.enter_context(socket.socket())
        listener.bind(("127.0.0.1", 0))
        listener.listen(2)
        run.port = listener.getsockname()[1]

    @classmethod
    async def sample_init(cls, task_name, config, metadata):
        run = _current.get()
        key = metadata["__sample_id__"]
        require(
            config is None
            and not run.closed
            and key in run.plan
            and task_name == bridge.PREFIX + run.plan[key].family
            and key not in run.cleaned
            and all(env.key != key for env in run.active.values())
            and len(run.active) < 2,
            "Unexpected sandbox assignment",
        )
        slot = 0 if 0 not in run.active else 1
        env = cls(run, slot, key)
        run.active[slot] = env
        living = sum(peer.child.poll() is None for peer in run.active.values())
        run.peak = max(run.peak, living)
        return {"default": env}

    def __init__(self, run: _Run, slot: int, key: str) -> None:
        super().__init__()
        self.run, self.slot, self.key = run, slot, key
        self.used = False
        self.token = secrets.token_hex(16).encode()
        (run.root / str(slot)).write_bytes(self.token)
        self.child = subprocess.Popen(
            isolation._command(run.root, slot, run.port),
            cwd=run.root,
            env={},
            close_fds=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )

    async def exec(
        self,
        cmd: list[str],
        input: str | bytes | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        user: str | None = None,
        timeout: int | None = None,
        timeout_retry: bool = True,
        concurrency: bool = True,
    ) -> ExecResult[str]:
        # Inspect asks about root at setup. Never run its probe or any user command.
        if user is not None:
            raise SandboxUserUnsupportedError("Fixed unprivileged worker only")
        if (
            self.used
            or self.run.active.get(self.slot) is not self
            or type(cmd) is not list
            or len(cmd) != 3
            or cmd[:2] != ["receive", self.key]
            or cmd[2] not in ("release", "hold", "invalid", "timeout")
            or any(x is not None for x in (input, cwd, timeout))
            or env
        ):
            raise PermissionError("Only one bound QA operation is allowed")
        self.used = True
        # Never retry an operation on timeout. Let the bounded wait finish on
        # cancellation so the sample cleanup cannot race its own child.
        return await anyio.to_thread.run_sync(self._receive, cmd[2])

    def _receive(self, decision: str) -> ExecResult[str]:
        job = self.run.plan[self.key].job()
        # Invalid and expired replies also leave the receiver unchanged.
        action = "release" if decision == "release" else "hold"
        child = self.child
        child.stdin.write(isolation._request(job, action) + b"1\n")
        child.stdin.close()
        try:
            code = child.wait(timeout=isolation._TIMEOUT)
        except subprocess.TimeoutExpired:
            raise TimeoutError("sandbox worker timed out") from None
        proof = child.stdout.read(len(self.token))
        require(proof == self.token, "Sandbox canary or isolation check failed")
        data = child.stdout.read(isolation._LIMIT + 1)
        isolation._verify(job, action, code, data)
        return ExecResult(True, code, data.decode().strip(), "")

    async def read_file(self, file, text=True, *, user=None):
        raise PermissionError("No file access")

    async def write_file(self, file, contents, *, user=None):
        raise PermissionError("No file access")

    def close(self) -> None:
        if self.run.active.get(self.slot) is not self:
            raise RuntimeError("Stale sandbox cleanup")
        with self.child:
            self.child.kill()
        del self.run.active[self.slot]

    @classmethod
    async def sample_cleanup(cls, task_name, config, environments, interrupted) -> None:
        env = environments["default"]
        env.close()
        if not interrupted and env.used and env.child.returncode == 0:
            env.run.cleaned.add(env.key)

    @classmethod
    async def task_cleanup(cls, task_name, config, cleanup) -> None:
        run = _current.get()
        run.closed = cleanup and not run.active
        run.close()


def _task(family: str, active: set, cleaned: set, peaks: list):
    base = bridge.build_task(family, active, cleaned, peaks)
    (reference,) = base.scorer

    @scorer(metrics=[mean()])
    def isolated():
        async def score(state: TaskState, target: Target) -> Score:
            # Use the actual transcript's disposition. Preserve the original
            # mock scorer as a reference and require full state agreement.
            record = await reference(state, target)
            decision = record.metadata["decision"]
            result = await sandbox().exec(["receive", state.sample_id, decision])
            require(result.success and result.returncode == 0, "Receiver failed")
            after = json.loads(result.stdout)
            check_effect(_current.get().plan[state.sample_id].job(), decision, after)
            require(encode(after) == encode(record.metadata["after"]), "Wrong state")
            record.metadata["after"] = after
            return record

        return score

    return task_with(
        base,
        scorer=isolated(),
        sandbox=PROVIDER,
        metadata={**base.metadata, "sandbox": PROVIDER},
    )


def verify_log(log) -> Counter:
    counts = bridge.verify_log(log)
    require(log.eval.sandbox.type == PROVIDER, "Wrong sandbox provider")
    for sample in log.samples:
        events = [e for e in sample.events if e.event == "sandbox"]
        require(len(events) == 1, "Missing or duplicate sandbox operation")
        event = events[0]
        data = next(iter(sample.scores.values())).metadata
        require(
            event.action == "exec"
            and event.cmd == f"receive {sample.id} {data['decision']}"
            and event.result == 0
            and event.input is None
            and not event.options
            and event.output == json.dumps(data["after"]),
            "Sandbox event disagrees with independent replay",
        )
        counts.update(sandbox_events=1)
    return counts


def run_qa() -> dict:
    with _session() as run, tempfile.TemporaryDirectory() as tmp:
        active, cleaned, peaks = set(), set(), []
        logs = bridge.inspect_eval(
            [_task(f, active, cleaned, peaks) for f in FAMILIES],
            model=bridge.mock_provider(run.plan),
            sandbox_cleanup=True,
            max_tasks=1,
            max_samples=2,
            max_sandboxes=2,
            log_dir=tmp,
            log_format="eval",
            display="none",
            log_realtime=False,
            log_model_api=False,
            log_samples=True,
            fail_on_error=True,
            retry_on_error=0,
        )
        require(
            len(logs) == 6
            and {log.eval.task for log in logs} == {bridge.PREFIX + f for f in FAMILIES}
            and len(run.plan) == 144
            and not active
            and run.peak == 2
            and run.cleaned == cleaned == set(run.plan)
            and run.closed
            and not run.root.exists(),
            "Incomplete Inspect sandbox lifecycle",
        )
        counts = Counter()
        for log in logs:
            counts.update(verify_log(bridge.read_eval_log(log.location)))
        return dict(
            inspect_version=VERSION,
            sandbox=PROVIDER,
            model=bridge.MODEL,
            model_inference=False,
            clock="virtual",
            families=len(logs),
            cleaned=len(cleaned),
            peak_active_sandboxes=run.peak,
            **counts,
        )


if __name__ == "__main__":
    try:
        print(json.dumps(run_qa(), indent=2))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Inspect receiver QA failed ({type(exc).__name__})") from None

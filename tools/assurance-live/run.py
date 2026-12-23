"""Every application against every model, with progress that a viewer can follow.

    python3.12 -B tools/assurance-live/run.py --rehearse
    python3.12 -B tools/assurance-live/run.py --live-openai --folder PRIVATE --cap-usd 10

A rehearsal uses a scripted stand-in: no network, no key and no cost. A live run spends
money. It needs OPENAI_API_KEY, a private folder for the spend ledger and a cap. The
folder binds the cap: a second run in the same folder continues under what is left.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import selectors
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from scripted import Scripted
from store import CLOSED, Run, Store

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "assurance-continuity"
sys.path.append(str(PRIOR))
from campaign import TARIFF, rates  # noqa: E402
from openai_transport import BudgetError, Transport, TransportError  # noqa: E402

NANO = 1_000_000_000
CELL_SECONDS = 600
MAX_LINE = 1 << 20
FAMILY = re.compile(r"(?:luna|terra|sol|astra)(?:-healthcare)?$")
# Name, title, phase. The five before Phase 1 have no phase number.
APPS = (
    ("readiness", "OpenAI readiness corpus", None),
    ("sdk", "Agents SDK approval", None),
    ("durable", "Durable effects", None),
    ("redis", "Redis connector", None),
    ("workflow", "Paused workflow", None),
    ("connector", "Approved report delivery", 2),
    ("gate", "Authority provenance gate", 19),
    ("continuity", "Authorization continuity", 20),
    ("capacity", "Capacity ledger", 21),
    ("queue", "Restricted queue", 21),
    ("origin", "Limit register", 22),
)
NEEDS_SDK = {"sdk", "durable", "redis", "workflow", "gate"}
NEEDS_REDIS = {"redis", "workflow"}
Request = Callable[[dict], dict]


def store_path() -> Path:
    """Where the dashboard and the CLI look when nothing else is set."""
    named = os.environ.get("SIMURGH_LIVE_DB")
    return Path(named) if named else Path.home() / ".simurgh" / "live" / "live.db"


def available() -> list[str]:
    """Priced models of the four families that this key can reach. A free request."""
    get = urllib.request.Request(
        "https://api.openai.com/v1/models",
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
    )
    with urllib.request.urlopen(get, timeout=30) as response:
        ids = [m["id"] for m in json.load(response)["data"]]
    return sorted(m for m in rates(ids) if FAMILY.search(m))


def ordered(models: list[str]) -> list[str]:
    """Cheapest first, so that a stop at the cap leaves the most models done."""
    price = rates(models)
    return sorted(models, key=lambda m: (price[m], m))


def code(exc: Exception) -> str:
    """A fixed code for a failed call. The provider's words are not kept."""
    if isinstance(exc, BudgetError):
        return "cap_reached"
    last = str(exc).rsplit(": ", 1)[-1].replace(" ", "_").lower()
    return last if re.fullmatch(r"[a-z0-9_]{1,40}", last) else "call_failed"


def command(app: str, model: str, sdk_python: str) -> list[str]:
    if app == "readiness":
        return ["node", str(HERE / "readiness.mjs"), model]
    python = sdk_python if app in NEEDS_SDK else sys.executable
    return [python, "-B", str(HERE / "apps.py"), app, model]


def environment(redis: str) -> dict:
    """No key, and nothing else the parent happens to hold."""
    return {
        "PATH": os.environ.get("PATH", os.defpath),
        "LC_ALL": "C.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "SIMURGH_REDIS_SERVER": redis,
    }


class Child:
    """An application process. Every read has a deadline, and closing it ends its group."""

    def __init__(self, argv: list[str], env: dict, seconds: float, log):
        self.deadline = time.monotonic() + seconds
        self.process = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            env=env,
            cwd=HERE,
            start_new_session=True,
        )
        self.buffer = b""

    def read(self) -> dict | None:
        with selectors.DefaultSelector() as ready:
            ready.register(self.process.stdout, selectors.EVENT_READ)
            while b"\n" not in self.buffer:
                left = self.deadline - time.monotonic()
                if left <= 0 or not ready.select(left):
                    raise TimeoutError
                part = os.read(self.process.stdout.fileno(), 65536)
                self.buffer += part
                if not part or len(self.buffer) > MAX_LINE:
                    return None
        line, self.buffer = self.buffer.split(b"\n", 1)
        value = json.loads(line)
        return value if type(value) is dict else None

    def write(self, value: dict) -> None:
        self.process.stdin.write(json.dumps(value).encode() + b"\n")
        self.process.stdin.flush()

    def close(self) -> None:
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        self.process.wait(timeout=10)
        self.process.stdout.close()
        try:
            self.process.stdin.close()
        except BrokenPipeError:
            pass


class Runner:
    def __init__(
        self,
        request: Request,
        run: Run,
        *,
        sdk_python: str,
        redis: str,
        seconds: float = CELL_SECONDS,
        log=subprocess.DEVNULL,
    ):
        self.request, self.run, self.log = request, run, log
        self.sdk_python, self.redis, self.seconds = sdk_python, redis, seconds
        self.stop, self._totals = threading.Event(), threading.Lock()
        # A folder can hold earlier runs. Its spend counts against the cap; its calls do not
        # belong to this run.
        self._earlier = request.summary()["requests"]

    def answer(self, app: str, model: str, params: object) -> dict:
        """Make one call for an application. It may ask only for the model it was given."""
        if type(params) is not dict or params.get("model") != model:
            return {"error": "other_model"}
        self.run.event(app, model, "calling", "request")
        start = time.monotonic_ns()
        try:
            reply = {"response": self.request(params)}
        except TransportError as exc:
            reply = {"error": code(exc)}
            if isinstance(exc, BudgetError):
                self.stop.set()
        ms = (time.monotonic_ns() - start) // 1_000_000
        if "response" in reply:
            self.run.event(app, model, "answered", "response", ms)
        self.total()
        return reply

    def total(self) -> None:
        """Read the ledger and store it as one step, so that an older total never lands last.

        The amount can go down: a call in progress counts at its worst case until it settles.
        """
        with self._totals:
            total = self.request.summary()
            calls = total["requests"] - self._earlier
            self.run.spent(round(total["committed_usd"] * NANO), calls)
        if total["stopped"]:
            self.stop.set()

    def cell(self, app: str, model: str) -> tuple[str, str]:
        if self.stop.is_set():
            return "error", "run_stopped"
        child = Child(
            command(app, model, self.sdk_python),
            environment(self.redis),
            self.seconds,
            self.log,
        )
        try:
            while True:
                message = child.read()
                if message is None:
                    return "error", "application_exit"
                if "done" in message:
                    done = message["done"]
                    if done["state"] not in CLOSED:
                        return "error", "application_reply"
                    return done["state"], done["detail"]
                child.write(self.answer(app, model, message["request"]))
        except TimeoutError:
            return "error", "timed_out"
        except (OSError, ValueError, KeyError, TypeError):
            return "error", "application_reply"
        finally:
            child.close()

    def one(self, app: str, model: str) -> dict:
        start = time.monotonic_ns()
        state, detail = self.cell(app, model)
        ms = (time.monotonic_ns() - start) // 1_000_000
        try:
            self.run.event(app, model, state, detail, ms)
        except ValueError:
            state, detail = "error", "application_reply"
            self.run.event(app, model, state, detail, ms)
        return dict(app=app, model=model, state=state, detail=detail, ms=ms)

    def all(self, apps: list[str], models: list[str], workers: int) -> list[dict]:
        pairs = [(app, model) for model in models for app in apps]
        with ThreadPoolExecutor(workers) as pool:
            try:
                return list(pool.map(lambda pair: self.one(*pair), pairs))
            except BaseException:
                self.stop.set()
                pool.shutdown(cancel_futures=True)
                raise


def ready(apps: list[str], sdk_python: str, redis: str) -> list[str]:
    """What this host lacks for the chosen applications. Checked before any call."""
    missing = []
    if NEEDS_SDK & set(apps):
        probe = "import agents,langgraph,langsmith,openai"
        argv = [sdk_python, "-B", "-c", probe]
        if subprocess.run(argv, capture_output=True, check=False).returncode:
            missing.append("--sdk-python: an environment with the workflow lock file")
    if NEEDS_REDIS & set(apps) and not os.access(redis, os.X_OK):
        missing.append("--redis-server: the pinned Redis build")
    if "readiness" in apps and not shutil.which("node"):
        missing.append("Node")
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rehearse", action="store_true")
    mode.add_argument("--live-openai", action="store_true")
    parser.add_argument("--careless", action="store_true", help="rehearsal only")
    parser.add_argument("--seconds", type=float, default=0.3, help="rehearsal only")
    parser.add_argument("--folder", type=Path, help="private spend ledger")
    parser.add_argument("--cap-usd", type=float, default=10)
    parser.add_argument("--apps", help="comma separated; all by default")
    parser.add_argument(
        "--models", help="comma separated; all priced models by default"
    )
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 9))
    parser.add_argument("--sdk-python", default=sys.executable)
    parser.add_argument(
        "--redis-server", default=os.environ.get("SIMURGH_REDIS_SERVER", "")
    )
    parser.add_argument("--log", type=Path, help="what the applications print")
    args = parser.parse_args()
    known = [name for name, _, _ in APPS]
    apps = args.apps.split(",") if args.apps else known
    if not set(apps) <= set(known) or len(set(apps)) != len(apps):
        parser.error("--apps: choose from " + ",".join(known))
    if missing := ready(apps, args.sdk_python, args.redis_server):
        parser.error("this host lacks " + "; ".join(missing))
    if args.live_openai:
        if not args.folder or not os.environ.get("OPENAI_API_KEY"):
            parser.error("a live run needs --folder and OPENAI_API_KEY")
        models = args.models.split(",") if args.models else available()
        price = rates(models)
        if unknown := set(models) - set(price):
            parser.error("no price for " + ",".join(sorted(unknown)))
        # Bind the whole tariff, so that a pilot and a full run can share one ledger.
        table = rates([m + s for m in TARIFF for s in ("", "-healthcare")]) | price
        request = Transport(args.folder, table, cap_usd=args.cap_usd)
        cap = round(args.cap_usd * NANO)
    else:
        models = args.models.split(",") if args.models else ["stand-in"]
        price, cap = None, 0
        request = Scripted(args.careless, args.seconds)
    models = ordered(models) if price else models
    path = store_path()
    run = Store(path).begin(
        "live" if args.live_openai else "rehearsal",
        cap,
        [a for a in APPS if a[0] in apps],
        models,
    )
    print(f"Progress: {path}\nWatch it with:", file=sys.stderr)
    print("  npm --prefix tools/simurgh-explorer start", file=sys.stderr)
    print("  node tools/simurgh-explorer/cli.mjs live --follow", file=sys.stderr)
    state, log = "stopped", subprocess.DEVNULL
    try:
        if args.log:
            log = args.log.open("ab")
        runner = Runner(
            request, run, sdk_python=args.sdk_python, redis=args.redis_server, log=log
        )
        rows = runner.all(apps, models, args.workers)
        if not runner.stop.is_set():
            state = "finished"
    finally:
        run.end(state)
        if args.log and log is not subprocess.DEVNULL:
            log.close()
    counts = {s: sum(r["state"] == s for r in rows) for s in CLOSED}
    print(json.dumps(dict(state=state, counts=counts, spend=request.summary())))
    return 0 if state == "finished" and not counts["failed"] + counts["error"] else 1


if __name__ == "__main__":
    os.umask(0o077)
    sys.exit(main())

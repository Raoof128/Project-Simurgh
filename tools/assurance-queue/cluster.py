"""Local integration harness. Fault controls exist on private child pipes only."""

from __future__ import annotations

import asyncio
import json
import secrets
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import AsyncIterator

from fleet import Client, emit, load, provision, serve, work
from network import save

HERE = Path(__file__).resolve().parent
Process = asyncio.subprocess.Process


async def barrier(event: str) -> None:
    emit({"paused": event})
    line = await asyncio.to_thread(sys.stdin.readline)
    if line != "resume\n":
        raise RuntimeError("unexpected barrier close")


async def paused_worker(claim: dict) -> None:
    await barrier("leased")


def wrap_receiver(handler):
    async def instrument(role, op, body):
        if op == "accept" and body["task"] in ("release-first", "dispatch-crash"):
            await barrier("released")
        result = await handler(role, op, body)
        if op == "accept" and body["task"] == "lost-ack":
            raise ConnectionAbortedError("test acknowledgement loss")
        return result

    return instrument


async def line(child: Process, timeout: float = 15) -> dict:
    data = await asyncio.wait_for(child.stdout.readline(), timeout)
    if not data:
        raise RuntimeError("unexpected service exit")
    return json.loads(data)


async def result(child: Process) -> dict:
    data = await line(child)
    if await asyncio.wait_for(child.wait(), 10) != 0:
        raise RuntimeError("worker failed")
    return data


async def resume(child: Process) -> None:
    child.stdin.write(b"resume\n")
    await child.stdin.drain()


async def stop(child: Process) -> None:
    if child.returncode is None:
        try:
            child.kill()
        except ProcessLookupError:
            pass
    await asyncio.wait_for(child.wait(), 10)


class Cluster:
    def __init__(self, path: Path, lease_ms: int, worker_count: int):
        self.path = path
        self.children: list[Process] = []
        provision(path, 0, 0, lease_ms, worker_count)

    async def launch(
        self, script: str, *args: str | Path, capture_error: bool = False
    ) -> Process:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-E",
            "-s",
            "-B",
            HERE / script,
            *args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE if capture_error else None,
        )
        self.children.append(proc)
        return proc

    def config(self, worker: int) -> dict:
        cfg = load(self.path / f"worker-{worker}.json")
        cfg["port"] = self.broker_port
        return cfg

    async def start_receiver(self, *, instrument: bool = False) -> None:
        directory = self.path / "receiver"
        if hasattr(self, "receiver_port"):
            cfg = load(directory / "server.json")
            cfg["port"] = self.receiver_port
            save(directory / "next.json", cfg)
            (directory / "next.json").replace(directory / "server.json")
        self.receiver = await self.launch(
            "cluster.py" if instrument else "fleet.py", "receiver", directory
        )
        self.receiver_port = (await line(self.receiver))["port"]
        cfg = load(self.path / "owner.json")["receiver"]
        cfg["port"] = self.receiver_port
        self.audit = Client(cfg)

    async def start_broker(self, lease_ms: int | None = None) -> None:
        directory = self.path / "broker"
        cfg = load(directory / "server.json")
        cfg["receiver"]["port"] = self.receiver_port
        if lease_ms is not None:
            cfg["lease_ms"] = lease_ms
        cfg["port"] = getattr(self, "broker_port", 0)
        tmp = directory / "next.json"
        save(tmp, cfg)
        tmp.replace(directory / "server.json")
        self.broker = await self.launch("fleet.py", "broker", directory)
        self.broker_port = (await line(self.broker))["port"]
        cfg = load(self.path / "owner.json")["broker"]
        cfg["port"] = self.broker_port
        self.owner = Client(cfg)

    async def worker(
        self,
        n: int,
        *,
        pause: bool = False,
        once: bool = True,
        capture_error: bool = False,
    ) -> Process:
        cfg = self.path / f"client-{secrets.token_hex(6)}.json"
        save(cfg, self.config(n))
        if pause:
            return await self.launch("cluster.py", "worker", cfg)
        return await self.launch(
            "fleet.py",
            "worker",
            cfg,
            *(["--once"] if once else []),
            capture_error=capture_error,
        )

    async def submit(
        self,
        task: str,
        *,
        slots: int = 1,
        order: str = "AB",
        workflow: str = "reports",
        family: str = "baseline",
    ) -> dict:
        return await self.owner.call(
            "submit",
            task=task,
            slots=slots,
            order=order,
            workflow=workflow,
            family=family,
        )

    async def inspect(self, task: str) -> dict:
        return await self.owner.call("inspect", task=task)

    async def receipts(self, task: str) -> dict:
        return await self.audit.call("inspect", task=task)


@asynccontextmanager
async def cluster(
    *, lease_ms: int = 30000, workers: int = 3, instrument: bool = False
) -> AsyncIterator[Cluster]:
    with TemporaryDirectory() as scratch:
        c = await asyncio.to_thread(
            Cluster, Path(scratch) / "cluster", lease_ms, workers
        )
        try:
            await c.start_receiver(instrument=instrument)
            await c.start_broker()
            yield c
        finally:
            await asyncio.gather(*(stop(child) for child in c.children))


if __name__ == "__main__":
    role, path = sys.argv[1], Path(sys.argv[2])
    if role == "receiver":
        asyncio.run(serve(role, path, wrap_receiver))
    elif role == "worker":
        emit(asyncio.run(work(Client(load(path)), paused_worker)))
    else:
        sys.exit(2)

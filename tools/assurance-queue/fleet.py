"""Run a Phase 21 queue, receiver, distributed worker or owner command."""

from __future__ import annotations

import argparse
import asyncio
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Awaitable, Callable

from network import Client, Denied, Unavailable, listen, load, provision
from stores import Queue, Receiver, contracts


class Sink:
    def __init__(self, store: Receiver):
        self.store = store

    async def __call__(self, role: str, op: str, body: dict) -> dict:
        methods = {
            ("dispatch", "accept"): self.store.accept,
            ("dispatch", "receipt"): self.store.receipt,
            ("audit", "inspect"): self.store.inspect,
        }
        if (role, op) not in methods:
            raise Denied()
        return await asyncio.to_thread(methods[role, op], **body)


class Broker:
    def __init__(self, store: Queue, receiver: Client, lease_ms: int):
        self.store = store
        self.receiver = receiver
        self.lease_ms = lease_ms

    async def __call__(self, role: str, op: str, body: dict) -> dict:
        if role == "owner":
            methods = {
                "submit": self.store.submit,
                "cancel": self.store.cancel,
                "inspect": self.store.inspect,
            }
            if op in methods:
                return await asyncio.to_thread(methods[op], **body)
            if op == "reconcile":
                action = await asyncio.to_thread(self.store.lookup, **body)
                return await self.resolve(body["task"], body["key"], action, send=False)
        if role.startswith("worker-"):
            if op == "claim" and not body:
                return await asyncio.to_thread(self.store.claim, role, self.lease_ms)
            if op == "complete" and set(body) == {
                "task",
                "key",
                "attempt",
                "lease",
                "action",
            }:
                decision = await asyncio.to_thread(self.store.release, role, **body)
                if decision["status"] != "released":
                    return decision
                return await self.resolve(
                    body["task"], body["key"], decision["action"], send=True
                )
        raise Denied()

    async def resolve(self, task: str, key: str, action: dict, *, send: bool) -> dict:
        expected = {"task": task, "key": key, "action": action}
        try:
            if send:
                receipt = await self.receiver.call("accept", **expected)
            else:
                receipt = await self.receiver.call("receipt", task=task, key=key)
        except (Unavailable, Denied, ValueError):
            receipt = None
        # No retry even if we lost the connection before observing any reply.
        confirmed = contracts.wire(receipt) == contracts.wire(expected)
        return await asyncio.to_thread(self.store.finish, task, key, confirmed)


async def serve(role: str, folder: Path, wrap: Callable | None = None) -> None:
    config = load(folder / "server.json")
    db = folder / "state.db"
    if role == "receiver":
        handler = Sink(Receiver(db, config["cluster"]))
    else:
        handler = Broker(
            Queue(db, config["cluster"]), Client(config["receiver"]), config["lease_ms"]
        )
    server = await listen(folder, config, wrap(handler) if wrap else handler)
    async with server:
        emit(dict(ready=role, port=server.sockets[0].getsockname()[1]))
        await server.serve_forever()


def proposal(claim: dict) -> dict:
    action = contracts.actions(claim["workflow"], claim["family"])[claim["key"]]
    return dict(
        task=claim["task"],
        key=claim["key"],
        attempt=claim["attempt"],
        lease=claim["lease"],
        action=action,
    )


async def work(
    client: Client, pause: Callable[[dict], Awaitable[None]] | None = None
) -> dict:
    claim = await client.call("claim")
    if claim["status"] == "idle":
        return claim
    if pause:
        await pause(claim)
    result = await client.call("complete", **proposal(claim))
    # No bearer or lease material in process output.
    return dict(
        task=claim["task"], key=claim["key"], attempt=claim["attempt"], **result
    )


async def worker(client: Client, once: bool) -> None:
    delay = 0.05
    while True:
        try:
            result = await work(client)
            if once or result["status"] != "idle":
                emit(result)
            if once:
                return
            delay = min(max(0.05, delay * 2), 0.5) if result["status"] == "idle" else 0
        except Unavailable:
            if once:
                raise
            # Only poll for a new claim. Never replay a completion on a timeout.
            delay = min(max(0.1, delay * 2), 3)
        await asyncio.sleep(delay)


def emit(value: dict) -> None:
    print(json.dumps(value, sort_keys=True), flush=True)


async def main(args: argparse.Namespace) -> None:
    cmd = args.command
    if cmd == "init":
        provision(
            args.path, args.broker_port, args.receiver_port, args.lease_ms, args.workers
        )
    elif cmd in ("receiver", "broker"):
        await serve(cmd, args.path)
    elif cmd == "worker":
        await worker(Client(load(args.path)), args.once)
    else:
        owner = load(args.path)
        client = Client(owner["receiver" if cmd == "receipts" else "broker"])
        body = {"task": args.task}
        if cmd == "submit":
            body.update(
                workflow=args.workflow,
                family=args.family,
                slots=args.slots,
                order=args.order,
            )
        elif cmd in ("cancel", "reconcile"):
            body.update(key=args.key)
        emit(await client.call("inspect" if cmd == "receipts" else cmd, **body))


def parse() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for op in (
        "init",
        "receiver",
        "broker",
        "worker",
        "submit",
        "cancel",
        "inspect",
        "receipts",
        "reconcile",
    ):
        p = commands.add_parser(op)
        p.add_argument("path", type=Path)
        if op == "init":
            p.add_argument("--workers", type=int, default=2)
            p.add_argument("--broker-port", type=int, default=17431)
            p.add_argument("--receiver-port", type=int, default=17432)
            p.add_argument("--lease-ms", type=int, default=10000)
        elif op == "worker":
            p.add_argument("--once", action="store_true")
        elif op not in ("receiver", "broker"):
            p.add_argument("task")
            if op == "submit":
                p.add_argument(
                    "--workflow", choices=("reports", "job_tickets"), default="reports"
                )
                p.add_argument("--family", default="baseline")
                p.add_argument("--slots", type=int, choices=(1, 2), default=1)
                p.add_argument("--order", choices=("AB", "BA"), default="AB")
            elif op in ("cancel", "reconcile"):
                p.add_argument("key", choices=("A", "B"))
    return parser.parse_args()


if __name__ == "__main__":
    try:
        asyncio.run(main(parse()))
    except KeyboardInterrupt:
        pass
    except (
        OSError,
        sqlite3.Error,
        subprocess.SubprocessError,
        KeyError,
        TypeError,
        ValueError,
        Denied,
        Unavailable,
    ) as exc:
        sys.exit(f"Queue command failed ({type(exc).__name__})")

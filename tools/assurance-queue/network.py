"""Bounded one-request TLS connections and separate credentials per role."""

from __future__ import annotations

import asyncio
import hmac
import logging
import os
import secrets
import ssl
import subprocess
from pathlib import Path
from typing import Awaitable, Callable

from stores import Queue, Receiver, contracts

LIMIT = 32768
TIMEOUT = 8
Handler = Callable[[str, str, dict], Awaitable[dict]]


class Unavailable(Exception):
    """The other service gave no trustworthy definitive result."""


class Denied(Exception):
    """The authenticated role has no such operation."""


def save(path: Path, data: dict) -> None:
    with open(path, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
        stream.write(contracts.wire(data))


def load(path: Path) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise ValueError("expected a private configuration file")
    return contracts.decode(path.read_bytes())


def provision(
    root: Path, broker_port: int, receiver_port: int, lease_ms: int, workers: int
) -> None:
    if (
        not 1 <= workers <= 32
        or not 100 <= lease_ms <= 300000
        or any(
            type(port) is not int or not 0 <= port <= 65535
            for port in (broker_port, receiver_port)
        )
        or broker_port == receiver_port != 0
    ):
        raise ValueError("invalid cluster settings")
    root.mkdir(mode=0o700)
    (root / ".gitignore").write_text("*\n", encoding="ascii")
    cluster = secrets.token_hex(16)
    endpoints = {}
    for role, port, store in (
        ("receiver", receiver_port, Receiver),
        ("broker", broker_port, Queue),
    ):
        folder = root / role
        folder.mkdir(mode=0o700)
        store(folder / "state.db", cluster, create=True)
        # Per-service certificates prevent a worker endpoint being confused with the sink.
        name = f"{role}.simurgh.invalid"
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-sha256",
                "-nodes",
                "-days",
                "7",
                "-subj",
                f"/CN={name}",
                "-addext",
                f"subjectAltName=DNS:{name}",
                "-keyout",
                str(folder / "key.pem"),
                "-out",
                str(folder / "cert.pem"),
            ],
            timeout=30,
            check=True,
            stdin=subprocess.DEVNULL,
            capture_output=True,
        )
        (folder / "key.pem").chmod(0o600)
        endpoints[role] = dict(
            host="127.0.0.1",
            port=port,
            name=name,
            certificate=(folder / "cert.pem").read_text(encoding="ascii"),
        )
    dispatch = secrets.token_hex(32)
    audit = secrets.token_hex(32)
    tokens = {f"worker-{i}": secrets.token_hex(32) for i in range(1, workers + 1)}
    for principal, token in tokens.items():
        save(
            root / f"{principal}.json",
            dict(**endpoints["broker"], role=principal, token=token),
        )
    tokens["owner"] = secrets.token_hex(32)
    save(
        root / "owner.json",
        dict(
            broker=dict(**endpoints["broker"], role="owner", token=tokens["owner"]),
            receiver=dict(**endpoints["receiver"], role="audit", token=audit),
        ),
    )
    save(
        root / "receiver" / "server.json",
        dict(
            cluster=cluster,
            bind="127.0.0.1",
            port=receiver_port,
            tokens={"dispatch": dispatch, "audit": audit},
        ),
    )
    save(
        root / "broker" / "server.json",
        dict(
            cluster=cluster,
            bind="127.0.0.1",
            port=broker_port,
            lease_ms=lease_ms,
            tokens=tokens,
            receiver=dict(**endpoints["receiver"], role="dispatch", token=dispatch),
        ),
    )


def context(server: Path | None = None) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    if server:
        ctx.load_cert_chain(server / "cert.pem", server / "key.pem")
    return ctx


async def close(writer: asyncio.StreamWriter) -> None:
    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), 1)
    except (OSError, TimeoutError):
        pass


async def read(reader: asyncio.StreamReader) -> dict:
    line = await reader.readline()
    if not line.endswith(b"\n") or len(line) > LIMIT:
        raise ValueError("invalid frame")
    data = contracts.decode(line)
    if type(data) is not dict:
        raise ValueError("invalid envelope")
    return data


class Client:
    def __init__(self, config: dict):
        self.config = config
        self.tls = context()
        self.tls.load_verify_locations(cadata=config["certificate"])

    async def call(self, op: str, **body) -> dict:
        cfg = self.config
        line = (
            contracts.wire(dict(role=cfg["role"], token=cfg["token"], op=op, body=body))
            + b"\n"
        )
        if len(line) > LIMIT:
            raise ValueError("oversized request")
        try:
            async with asyncio.timeout(TIMEOUT):
                reader, writer = await asyncio.open_connection(
                    cfg["host"],
                    cfg["port"],
                    ssl=self.tls,
                    server_hostname=cfg["name"],
                    limit=LIMIT,
                )
                try:
                    writer.write(line)
                    await writer.drain()
                    response = await read(reader)
                finally:
                    await close(writer)
        except (OSError, TimeoutError, ValueError, RecursionError) as exc:
            raise Unavailable("transport") from exc
        if response.get("error") == "denied":
            raise Denied("denied")
        if response.get("error") == "invalid":
            raise ValueError("invalid request")
        if set(response) != {"result"} or type(response["result"]) is not dict:
            raise Unavailable("unavailable")
        return response["result"]


async def listen(folder: Path, config: dict, handler: Handler) -> asyncio.Server:
    tokens = config["tokens"]
    active = 0

    async def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        nonlocal active
        if active >= 64:
            await close(writer)
            return
        active += 1
        try:
            try:
                async with asyncio.timeout(4):
                    req = await read(reader)
                if (
                    set(req) != {"role", "token", "op", "body"}
                    or type(req["body"]) is not dict
                    or type(req["op"]) is not str
                ):
                    raise ValueError("schema")
                who, token = req["role"], req["token"]
                if (
                    type(who) is not str
                    or who not in tokens
                    or type(token) is not str
                    or not token.isascii()
                    or not hmac.compare_digest(tokens[who], token)
                ):
                    raise Denied("denied")
                response = {"result": await handler(who, req["op"], req["body"])}
            except Denied:
                response = {"error": "denied"}
            except (TypeError, ValueError, KeyError, OverflowError, RecursionError):
                response = {"error": "invalid"}
            except (ConnectionError, TimeoutError):
                return
            except Exception as exc:
                logging.error("Service failure (%s)", type(exc).__name__)
                response = {"error": "unavailable"}
            writer.write(contracts.wire(response) + b"\n")
            await asyncio.wait_for(writer.drain(), 2)
        except (OSError, TimeoutError):
            pass
        finally:
            active -= 1
            await close(writer)

    return await asyncio.start_server(
        serve,
        config["bind"],
        config["port"],
        ssl=context(folder),
        limit=LIMIT,
        ssl_handshake_timeout=4,
        ssl_shutdown_timeout=1,
        backlog=64,
    )

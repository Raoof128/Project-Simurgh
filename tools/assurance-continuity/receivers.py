"""An owned, idempotent SQLite test receiver. No outbound transports."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, Iterator

Action = dict[str, str]


class StorageError(RuntimeError):
    """Hold the task. The store may have lost an acknowledgement or an audit record."""


def encode(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


@contextmanager
def transaction(path: Path, *, write: bool = True) -> Iterator[sqlite3.Connection]:
    """Never recreate a lost store on the way to dispatch or reconcile."""
    try:
        if not path.is_file() or path.is_symlink():
            raise StorageError("store missing or redirected")
        uri = path.absolute().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True, timeout=2.0)) as db:
            with db:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db
    except (OSError, sqlite3.Error) as exc:
        raise StorageError("storage unavailable, hold task") from exc


class Receiver:
    """Each task has its own receiver database. Keys remain stable across handoffs."""

    def __init__(self, path: Path, *, create: bool = False) -> None:
        self.path = path
        if create:
            try:
                path.touch(mode=0o600, exist_ok=False)
            except OSError as exc:
                raise StorageError("cannot create receiver") from exc
            with transaction(path) as db:
                db.execute(
                    "CREATE TABLE effects(seq INTEGER PRIMARY KEY, key TEXT UNIQUE, payload TEXT NOT NULL)"
                )
                db.execute(
                    "CREATE TABLE arrivals(seq INTEGER PRIMARY KEY, key TEXT, payload TEXT, status TEXT)"
                )

    def send(self, key: str, action: Action) -> str:
        if type(key) is not str or action.get("id") != key:
            raise ValueError("wrong receiver binding")
        payload = encode(action)
        with transaction(self.path) as db:
            prior = db.execute(
                "SELECT payload FROM effects WHERE key=?", (key,)
            ).fetchone()
            if prior is None:
                db.execute(
                    "INSERT INTO effects(key,payload) VALUES(?,?)", (key, payload)
                )
                status = "inserted"
            elif prior[0] == payload:
                status = "duplicate"
            else:
                status = "conflict"
            db.execute(
                "INSERT INTO arrivals(key,payload,status) VALUES(?,?,?)",
                (key, payload, status),
            )
        return "conflict" if status == "conflict" else "observed"

    def matches(self, key: str, action: Action) -> bool:
        with transaction(self.path, write=False) as db:
            row = db.execute(
                "SELECT payload FROM effects WHERE key=?", (key,)
            ).fetchone()
            if row is not None and row[0] != encode(action):
                raise StorageError("receiver payload differs from approved action")
            return row is not None

    def snapshot(self) -> dict[str, list[dict[str, Any]]]:
        with transaction(self.path, write=False) as db:
            receipts = [
                {"key": key, "action": json.loads(payload)}
                for key, payload in db.execute(
                    "SELECT key,payload FROM effects ORDER BY seq"
                )
            ]
            arrivals = [
                {"key": key, "action": json.loads(payload), "status": status}
                for key, payload, status in db.execute(
                    "SELECT key,payload,status FROM arrivals ORDER BY seq"
                )
            ]
        return {"receipts": receipts, "arrivals": arrivals}

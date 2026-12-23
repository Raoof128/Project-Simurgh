"""Progress of live runs, for a viewer on the same host. Private and outside Git.

A run holds the applications, the models and one event for each change. An event names an
application, a model, a state and a short code. Prompts, answers, response ids and keys
have no column here.
"""

from __future__ import annotations

import re
import sqlite3
import threading
import time
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Iterator

KIND = "live-v1"
OPEN = ("calling", "answered")
CLOSED = ("passed", "held", "failed", "error")
_NAME = re.compile(r"[a-z0-9][a-z0-9.-]{0,63}")
_CODE = re.compile(r"[a-z0-9_]{1,40}")
_TITLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ,-]{0,63}")
_SCHEMA = (
    "CREATE TABLE identity(kind TEXT NOT NULL)",
    f"INSERT INTO identity VALUES('{KIND}')",
    """CREATE TABLE runs(id INTEGER PRIMARY KEY, mode TEXT NOT NULL
        CHECK(mode IN ('live','rehearsal')), started_ms INTEGER NOT NULL,
        beat_ms INTEGER NOT NULL, ended_ms INTEGER, cap_nano INTEGER NOT NULL,
        spent_nano INTEGER NOT NULL DEFAULT 0, requests INTEGER NOT NULL DEFAULT 0,
        state TEXT NOT NULL CHECK(state IN ('running','finished','stopped')))""",
    """CREATE TABLE apps(run INTEGER NOT NULL REFERENCES runs(id), app TEXT NOT NULL,
        title TEXT NOT NULL, phase INTEGER, position INTEGER NOT NULL,
        PRIMARY KEY(run,app))""",
    """CREATE TABLE models(run INTEGER NOT NULL REFERENCES runs(id), model TEXT NOT NULL,
        position INTEGER NOT NULL, PRIMARY KEY(run,model))""",
    """CREATE TABLE events(seq INTEGER PRIMARY KEY, run INTEGER NOT NULL,
        at_ms INTEGER NOT NULL, app TEXT NOT NULL, model TEXT NOT NULL,
        state TEXT NOT NULL CHECK(state IN
            ('calling','answered','passed','held','failed','error')),
        detail TEXT NOT NULL, ms INTEGER,
        FOREIGN KEY(run,app) REFERENCES apps(run,app),
        FOREIGN KEY(run,model) REFERENCES models(run,model))""",
    "CREATE INDEX by_run ON events(run,seq)",
    """CREATE TRIGGER kept_event BEFORE UPDATE ON events
    BEGIN SELECT RAISE(ABORT,'an event is fixed'); END""",
    """CREATE TRIGGER kept_row BEFORE DELETE ON events
    BEGIN SELECT RAISE(ABORT,'an event is fixed'); END""",
)


def now_ms() -> int:
    return time.time_ns() // 1_000_000


def _match(pattern: re.Pattern, value: object) -> str:
    if type(value) is not str or not pattern.fullmatch(value):
        raise ValueError("invalid name")
    return value


class Store:
    def __init__(self, path: Path):
        self.path = Path(path).absolute()
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.path.is_symlink():
            raise OSError("unsafe store path")
        try:
            self.path.touch(mode=0o600, exist_ok=False)
            with self.connect() as db:
                for statement in _SCHEMA:
                    db.execute(statement)
        except FileExistsError:
            with self.connect() as db:
                if db.execute("SELECT kind FROM identity").fetchall() != [(KIND,)]:
                    raise ValueError("not a live run store") from None

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        uri = self.path.as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True, timeout=10)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db

    def begin(self, mode: str, cap_nano: int, apps: list, models: list) -> Run:
        """`apps` holds (name, title, phase or None), in the order to show them."""
        rows = [(_match(_NAME, a), _match(_TITLE, t), p) for a, t, p in apps]
        names = [_match(_NAME, m) for m in models]
        if not rows or not names:
            raise ValueError("an empty run")
        at = now_ms()
        with self.connect() as db:
            run = db.execute(
                "INSERT INTO runs(mode,started_ms,beat_ms,cap_nano,state) "
                "VALUES(?,?,?,?,'running')",
                (mode, at, at, cap_nano),
            ).lastrowid
            db.executemany(
                "INSERT INTO apps VALUES(?,?,?,?,?)",
                [(run, a, t, p, i) for i, (a, t, p) in enumerate(rows)],
            )
            db.executemany(
                "INSERT INTO models VALUES(?,?,?)",
                [(run, m, i) for i, m in enumerate(names)],
            )
        return Run(self, run)


class Run:
    """The one writer of a run. A heartbeat lets a viewer tell a slow run from a dead one."""

    def __init__(self, store: Store, number: int):
        self.store, self.id = store, number
        self._closed = threading.Event()
        self._beat = threading.Thread(target=self._beats, daemon=True)
        self._beat.start()

    def _beats(self) -> None:
        while not self._closed.wait(1):
            try:
                with self.store.connect() as db:
                    db.execute(
                        "UPDATE runs SET beat_ms=? WHERE id=?", (now_ms(), self.id)
                    )
            except (OSError, sqlite3.Error):
                continue  # A missed beat shows as a late one. The next may succeed.

    def event(
        self, app: str, model: str, state: str, detail: str, ms: int | None = None
    ) -> int:
        with self.store.connect() as db:
            return db.execute(
                "INSERT INTO events(run,at_ms,app,model,state,detail,ms) "
                "VALUES(?,?,?,?,?,?,?)",
                (self.id, now_ms(), app, model, state, _match(_CODE, detail), ms),
            ).lastrowid

    def spent(self, nano: int, requests: int) -> None:
        with self.store.connect() as db:
            # Two workers can report out of order. Neither figure goes down.
            db.execute(
                "UPDATE runs SET spent_nano=max(spent_nano,?),"
                "requests=max(requests,?) WHERE id=?",
                (nano, requests, self.id),
            )

    def end(self, state: str) -> None:
        self._closed.set()
        self._beat.join()
        with self.store.connect() as db:
            db.execute(
                "UPDATE runs SET state=?,ended_ms=?,beat_ms=? WHERE id=?",
                (state, now_ms(), now_ms(), self.id),
            )

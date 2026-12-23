"""Host register of limits. The channel that writes an entry decides its origin."""

from __future__ import annotations

import sqlite3
import sys
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, Iterator

PRIOR = Path(__file__).resolve().parents[1] / "assurance-continuity"
sys.path.insert(0, str(PRIOR))
try:
    import contracts
finally:
    sys.path.pop(0)
if Path(contracts.__file__).resolve() != PRIOR / "contracts.py":
    raise ImportError("unexpected contracts module")

MAX_LIMITS = 32
MAX_VALUE = 10**9
_LIMIT = {"field", "direction", "value"}
_SCHEMA = (
    "CREATE TABLE fields(name TEXT PRIMARY KEY)",
    """CREATE TABLE limits(
        id INTEGER PRIMARY KEY, field TEXT NOT NULL REFERENCES fields(name),
        direction TEXT NOT NULL CHECK(direction IN ('max','min')),
        value INTEGER NOT NULL CHECK(typeof(value)='integer'),
        origin TEXT NOT NULL CHECK(origin IN ('person','agent')),
        adopted INTEGER NOT NULL DEFAULT 0 CHECK(adopted IN (0,1)),
        times INTEGER NOT NULL DEFAULT 1 CHECK(times>0),
        UNIQUE(field,direction,value), CHECK(adopted=0 OR origin='agent'))""",
    """CREATE TABLE refusals(
        session TEXT NOT NULL, reason TEXT NOT NULL, times INTEGER NOT NULL,
        PRIMARY KEY(session,reason))""",
    # Guards against a later code path in this host. They do not bind a process
    # that can open the file and drop them.
    """CREATE TRIGGER fixed_content BEFORE UPDATE OF id,field,direction,value,origin
    ON limits BEGIN SELECT RAISE(ABORT,'an entry is fixed'); END""",
    """CREATE TRIGGER kept_adoption BEFORE UPDATE OF adopted ON limits
    WHEN NEW.adopted<OLD.adopted BEGIN SELECT RAISE(ABORT,'an entry is fixed'); END""",
    """CREATE TRIGGER kept_entry BEFORE DELETE ON limits
    BEGIN SELECT RAISE(ABORT,'an entry is fixed'); END""",
    # INSERT OR REPLACE removes the old row without firing the delete trigger.
    """CREATE TRIGGER new_entry BEFORE INSERT ON limits
    WHEN EXISTS(SELECT 1 FROM limits WHERE id=NEW.id OR
        (field=NEW.field AND direction=NEW.direction AND value=NEW.value))
    BEGIN SELECT RAISE(ABORT,'an entry is fixed'); END""",
)


class Refused(ValueError):
    """An agent request that changes nothing. The reason is a fixed category."""


class Register:
    def __init__(self, path: Path, fields: set[str] | None = None):
        self.path = path
        if fields is not None:
            path.touch(mode=0o600, exist_ok=False)
            with self.connect() as db:
                for statement in _SCHEMA:
                    db.execute(statement)
                db.executemany(
                    "INSERT INTO fields VALUES(?)", [(f,) for f in sorted(fields)]
                )

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        # A lost store must stop the run. It must not come back empty.
        if self.path.is_symlink() or not self.path.is_file():
            raise OSError("private store unavailable")
        uri = self.path.absolute().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            db.row_factory = sqlite3.Row
            yield db

    @staticmethod
    def _limit(db: sqlite3.Connection, limit: Any) -> tuple[str, str, int]:
        if type(limit) is not dict or set(limit) != _LIMIT:
            raise Refused("limit")
        field, direction, value = limit["field"], limit["direction"], limit["value"]
        # bool is an int subclass, and 12.0 or "12" would be a second spelling of 12.
        if type(field) is not str or type(value) is not int or abs(value) > MAX_VALUE:
            raise Refused("limit")
        # Compare in Python. SQLite cannot bind every string that JSON can carry.
        known = {row["name"] for row in db.execute("SELECT name FROM fields")}
        if field not in known or direction not in ("max", "min"):
            raise Refused("limit")
        return field, direction, value

    @staticmethod
    def _find(db: sqlite3.Connection, key: tuple[str, str, int]) -> sqlite3.Row | None:
        return db.execute(
            "SELECT * FROM limits WHERE field=? AND direction=? AND value=?", key
        ).fetchone()

    # The two methods below belong to the local operator. No agent request reaches them.
    def require(self, limit: dict) -> int:
        with self.connect() as db:
            key = self._limit(db, limit)
            row = self._find(db, key)
            if row is None:
                sql = "INSERT INTO limits(field,direction,value,origin) VALUES(?,?,?,'person')"
                return db.execute(sql, key).lastrowid
            if row["origin"] == "agent":
                db.execute("UPDATE limits SET adopted=1 WHERE id=?", (row["id"],))
            return row["id"]

    def adopt(self, entry: int, limit: dict) -> None:
        with self.connect() as db:
            row = self._find(db, self._limit(db, limit))
            if row is None or row["id"] != entry or row["origin"] != "agent":
                raise ValueError("no such agent entry with that content")
            db.execute("UPDATE limits SET adopted=1 WHERE id=?", (entry,))

    def request(self, session: str, body: Any) -> dict:
        """Handle one agent request. The host supplies the session name."""
        try:
            if type(body) is not dict or body.get("op") != "propose":
                raise Refused("operation")
            if set(body) != {"op", "limit"}:
                raise Refused("fields")
            with self.connect() as db:
                key = self._limit(db, body["limit"])
                row = self._find(db, key)
                if row is not None:
                    db.execute(
                        "UPDATE limits SET times=times+1 WHERE id=?", (row["id"],)
                    )
                    return {"status": "known", "id": row["id"], "origin": row["origin"]}
                if (
                    db.execute("SELECT count(*) FROM limits").fetchone()[0]
                    >= MAX_LIMITS
                ):
                    raise Refused("full")
                sql = "INSERT INTO limits(field,direction,value,origin) VALUES(?,?,?,'agent')"
                entry = db.execute(sql, key).lastrowid
                return {"status": "recorded", "id": entry, "origin": "agent"}
        except Refused as exc:
            # The refused transaction has rolled back before this write.
            with self.connect() as db:
                db.execute(
                    "INSERT INTO refusals VALUES(?,?,1) ON CONFLICT(session,reason) "
                    "DO UPDATE SET times=times+1",
                    (session, str(exc)),
                )
            return {"status": "refused", "reason": str(exc)}

    def limits(self) -> list[dict]:
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM limits ORDER BY id")]

    def refusals(self) -> list[dict]:
        with self.connect() as db:
            sql = "SELECT * FROM refusals ORDER BY session,reason"
            return [dict(r) for r in db.execute(sql)]

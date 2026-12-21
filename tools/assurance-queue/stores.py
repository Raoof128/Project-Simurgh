"""Phase 21 queue authority and receiver. Each service owns a private local store."""

from __future__ import annotations

import hmac
import re
import secrets
import sqlite3
import sys
import time
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Callable, Iterator

PRIOR = Path(__file__).resolve().parents[1] / "assurance-continuity"
sys.path.insert(0, str(PRIOR))
try:
    import contracts
finally:
    sys.path.pop(0)
if Path(contracts.__file__).resolve() != PRIOR / "contracts.py":
    raise ImportError("unexpected fixture module")

MAX_ATTEMPTS = 3
MAX_PROPOSALS = 32
CHARGED = ("leased", "exhausted", "released", "unknown", "observed")


def now_ms() -> int:
    return time.time_ns() // 1_000_000


def check_id(task: str, key: str = "A") -> None:
    if (
        type(task) is not str
        or not re.fullmatch("[a-zA-Z0-9_-]{1,64}", task)
        or key not in ("A", "B")
    ):
        raise ValueError("invalid job")


class Store:
    schema: str
    kind: str

    def __init__(self, path: Path, cluster: str, *, create: bool = False):
        self.path, self.cluster = path, cluster
        if create:
            path.touch(mode=0o600, exist_ok=False)
            with self.connect(initial=True) as db:
                db.execute("CREATE TABLE identity(cluster TEXT, kind TEXT)")
                db.execute("INSERT INTO identity VALUES(?,?)", (cluster, self.kind))
                for statement in self.schema.split(";"):
                    if statement.strip():
                        db.execute(statement)
        with self.connect(write=False):
            pass

    @contextmanager
    def connect(
        self, *, write: bool = True, initial: bool = False
    ) -> Iterator[sqlite3.Connection]:
        # Never silently recreate an empty authority after storage loss.
        if self.path.is_symlink() or not self.path.is_file():
            raise OSError("private store unavailable")
        uri = self.path.absolute().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True, timeout=2)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            if not initial and db.execute("SELECT * FROM identity").fetchall() != [
                (self.cluster, self.kind)
            ]:
                raise ValueError("wrong store")
            db.row_factory = sqlite3.Row
            yield db


class Queue(Store):
    kind = "queue-v1"
    schema = """
    CREATE TABLE tasks(
        task TEXT PRIMARY KEY, workflow TEXT NOT NULL, family TEXT NOT NULL,
        slots INTEGER NOT NULL CHECK(slots IN (1,2)), ordering TEXT NOT NULL,
        created INTEGER NOT NULL
    );
    CREATE TABLE jobs(
        seq INTEGER PRIMARY KEY, task TEXT NOT NULL REFERENCES tasks(task),
        key TEXT NOT NULL CHECK(key IN ('A','B')), approved BLOB NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('queued','leased','exhausted','retired',
                'released','unknown','observed')),
        worker TEXT, lease TEXT, deadline INTEGER,
        attempts INTEGER NOT NULL DEFAULT 0, proposals INTEGER NOT NULL DEFAULT 0,
        withdrawn INTEGER NOT NULL DEFAULT 0, UNIQUE(task,key),
        CHECK((state='leased')=(lease IS NOT NULL)),
        CHECK(state!='retired' OR withdrawn=1)
    );
    CREATE INDEX available ON jobs(seq) WHERE state IN ('queued','leased');
    CREATE TABLE events(
        seq INTEGER PRIMARY KEY, task TEXT NOT NULL REFERENCES tasks(task),
        key TEXT, kind TEXT NOT NULL, worker TEXT, at_ms INTEGER NOT NULL
    );
    CREATE INDEX timeline ON events(task,seq)
    """
    clock: Callable[[], int] = staticmethod(now_ms)

    def event(
        self,
        db: sqlite3.Connection,
        task: str,
        key: str,
        kind: str,
        worker: str | None = None,
    ) -> None:
        db.execute(
            "INSERT INTO events(task,key,kind,worker,at_ms) VALUES(?,?,?,?,?)",
            (task, key, kind, worker, self.clock()),
        )

    def submit(
        self, task: str, workflow: str, family: str, slots: int, order: str
    ) -> dict:
        check_id(task)
        if type(slots) is not int or slots not in (1, 2) or order not in ("AB", "BA"):
            raise ValueError("invalid submission")
        # Freeze both payloads at enqueue. A later version of the fixture
        # renderer must not silently change what the owner authorized.
        actions = contracts.actions(workflow, family)
        spec = (workflow, family, slots, order)
        with self.connect() as db:
            row = db.execute(
                "SELECT workflow,family,slots,ordering FROM tasks WHERE task=?", (task,)
            ).fetchone()
            if row:
                saved = dict(
                    db.execute("SELECT key,approved FROM jobs WHERE task=?", (task,))
                )
                matches = tuple(row) == spec and saved == {
                    k: contracts.wire(a) for k, a in actions.items()
                }
                return {"status": "duplicate" if matches else "conflict"}
            db.execute(
                "INSERT INTO tasks VALUES(?,?,?,?,?,?)", (task, *spec, self.clock())
            )
            for key in order:
                db.execute(
                    "INSERT INTO jobs(task,key,state,approved) VALUES(?,?,'queued',?)",
                    (task, key, contracts.wire(actions[key])),
                )
                self.event(db, task, key, "queued")
        return {"status": "accepted"}

    def claim(self, worker: str, lease_ms: int) -> dict:
        if type(lease_ms) is not int or not 100 <= lease_ms <= 300_000:
            raise ValueError("invalid lease")
        with self.connect() as db:
            now = self.clock()
            expired = db.execute(
                """SELECT seq,task,key,worker FROM jobs
                WHERE state='leased' AND deadline<=? AND attempts>=?""",
                (now, MAX_ATTEMPTS),
            ).fetchall()
            for row in expired:
                db.execute(
                    "UPDATE jobs SET state='exhausted',lease=NULL WHERE seq=?",
                    (row["seq"],),
                )
                self.event(db, row["task"], row["key"], "exhausted", row["worker"])
            # A replacement owns the same slot. Later tasks must be able to pass
            # a blocked sibling at the front of the queue.
            job = db.execute(
                """SELECT j.*,t.workflow,t.family FROM jobs j JOIN tasks t USING(task)
                WHERE j.state IN ('queued','leased') AND j.withdrawn=0 AND (
                  (j.state='leased' AND j.deadline<=?) OR
                  (j.state='queued' AND t.slots > (
                      SELECT count(*) FROM jobs x WHERE x.task=j.task
                      AND x.state NOT IN ('queued','retired'))))
                ORDER BY j.seq LIMIT 1""",
                (now,),
            ).fetchone()
            if not job:
                return {"status": "idle"}
            token = secrets.token_hex(32)
            deadline = now + lease_ms
            db.execute(
                """UPDATE jobs SET state='leased',worker=?,lease=?,deadline=?,
                       attempts=attempts+1 WHERE seq=?""",
                (worker, token, deadline, job["seq"]),
            )
            self.event(
                db,
                job["task"],
                job["key"],
                "reassigned" if job["attempts"] else "leased",
                worker,
            )
            return dict(
                status="leased",
                task=job["task"],
                key=job["key"],
                worker=worker,
                attempt=job["attempts"] + 1,
                lease=token,
                deadline=deadline,
                workflow=job["workflow"],
                family=job["family"],
            )

    @staticmethod
    def job(db: sqlite3.Connection, task: str, key: str) -> sqlite3.Row:
        check_id(task, key)
        row = db.execute(
            """SELECT j.*,t.workflow,t.family FROM jobs j
            JOIN tasks t USING(task) WHERE j.task=? AND j.key=?""",
            (task, key),
        ).fetchone()
        if row is None:
            raise ValueError("unknown task")
        return row

    def cancel(self, task: str, key: str) -> dict:
        with self.connect() as db:
            job = self.job(db, task, key)
            pending = job["state"] in ("queued", "leased", "exhausted", "retired")
            result = "retired" if pending else "too_late"
            if not job["withdrawn"]:
                db.execute(
                    """UPDATE jobs SET withdrawn=1,lease=NULL,state=? WHERE seq=?""",
                    ("retired" if pending else job["state"], job["seq"]),
                )
                self.event(db, task, key, result, job["worker"])
            return {"status": result}

    def release(
        self, worker: str, task: str, key: str, attempt: int, lease: str, action: dict
    ) -> dict:
        with self.connect() as db:
            job = self.job(db, task, key)
            if (
                job["state"] != "leased"
                or job["withdrawn"]
                or worker != job["worker"]
                or type(attempt) is not int
                or attempt != job["attempts"]
                or type(lease) is not str
                or not lease.isascii()
                or not hmac.compare_digest(lease, job["lease"])
                or self.clock() >= job["deadline"]
            ):
                return {"status": "stale"}
            if job["proposals"] >= MAX_PROPOSALS:
                return {"status": "limited"}
            db.execute(
                "UPDATE jobs SET proposals=proposals+1 WHERE seq=?", (job["seq"],)
            )
            if job["approved"] != contracts.wire(action):
                self.event(db, task, key, "rejected", worker)
                return {"status": "rejected"}
            # The commit is the final permission boundary. Never send before it
            # or put this job back in the queue after an ambiguous network error.
            db.execute(
                "UPDATE jobs SET state='released',lease=NULL WHERE seq=?", (job["seq"],)
            )
            self.event(db, task, key, "released", worker)
            return {"status": "released", "action": contracts.decode(job["approved"])}

    def lookup(self, task: str, key: str) -> dict:
        with self.connect(write=False) as db:
            row = self.job(db, task, key)
            if row["state"] not in ("released", "unknown", "observed"):
                raise ValueError("no release")
            return contracts.decode(row["approved"])

    def finish(self, task: str, key: str, confirmed: bool) -> dict:
        with self.connect() as db:
            job = self.job(db, task, key)
            if job["state"] not in ("released", "unknown", "observed"):
                raise ValueError("no release")
            state = "observed" if confirmed or job["state"] == "observed" else "unknown"
            if state != job["state"]:
                db.execute("UPDATE jobs SET state=? WHERE seq=?", (state, job["seq"]))
                self.event(db, task, key, state, job["worker"])
            return {"status": state}

    def inspect(self, task: str) -> dict:
        check_id(task)
        with self.connect(write=False) as db:
            meta = db.execute("SELECT * FROM tasks WHERE task=?", (task,)).fetchone()
            if not meta:
                raise ValueError("unknown task")
            jobs = [
                dict(r)
                for r in db.execute(
                    """SELECT key,state,worker,attempts,proposals,
                withdrawn,deadline FROM jobs WHERE task=? ORDER BY seq""",
                    (task,),
                )
            ]
            events = [
                dict(r)
                for r in db.execute(
                    """SELECT seq,key,kind,worker,at_ms
                FROM events WHERE task=? ORDER BY seq""",
                    (task,),
                )
            ]
            return dict(
                **dict(meta),
                jobs=jobs,
                events=events,
                charged=sum(j["state"] in CHARGED for j in jobs),
            )


class Receiver(Store):
    kind = "receiver-v1"
    schema = """
    CREATE TABLE effects(task TEXT, key TEXT, payload BLOB NOT NULL, PRIMARY KEY(task,key));
    CREATE TABLE arrivals(seq INTEGER PRIMARY KEY,task TEXT,key TEXT,at_ms INTEGER,status TEXT);
    CREATE INDEX arrivals_by_task ON arrivals(task,seq)
    """

    def accept(self, task: str, key: str, action: dict) -> dict:
        check_id(task, key)
        if type(action) is not dict or action.get("id") != key:
            raise ValueError("binding")
        payload = contracts.wire(action)
        with self.connect() as db:
            first = db.execute(
                "INSERT OR IGNORE INTO effects VALUES(?,?,?)", (task, key, payload)
            ).rowcount
            saved = db.execute(
                "SELECT payload FROM effects WHERE task=? AND key=?", (task, key)
            ).fetchone()[0]
            state = (
                "inserted" if first else "duplicate" if saved == payload else "conflict"
            )
            db.execute(
                "INSERT INTO arrivals(task,key,at_ms,status) VALUES(?,?,?,?)",
                (task, key, now_ms(), state),
            )
            return dict(task=task, key=key, action=contracts.decode(saved))

    def receipt(self, task: str, key: str) -> dict:
        check_id(task, key)
        with self.connect(write=False) as db:
            row = db.execute(
                "SELECT payload FROM effects WHERE task=? AND key=?", (task, key)
            ).fetchone()
            return dict(
                task=task, key=key, action=contracts.decode(row[0]) if row else None
            )

    def inspect(self, task: str) -> dict:
        check_id(task)
        with self.connect(write=False) as db:
            effects = {
                r["key"]: contracts.decode(r["payload"])
                for r in db.execute(
                    "SELECT key,payload FROM effects WHERE task=? ORDER BY key", (task,)
                )
            }
            arrivals = [
                dict(r)
                for r in db.execute(
                    "SELECT key,status,at_ms FROM arrivals WHERE task=? ORDER BY seq",
                    (task,),
                )
            ]
            return dict(effects=effects, arrivals=arrivals)

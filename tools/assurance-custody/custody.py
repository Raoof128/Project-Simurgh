"""Phase 23 receiver, monitor and worker. The Phase 21 modules are imported unchanged."""

import argparse
import asyncio
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from typing import Callable

QUEUE = Path(__file__).resolve().parents[1] / "assurance-queue"
sys.path.insert(0, str(QUEUE))
try:
    import fleet
    from network import Client, Denied, Unavailable, listen, load
    from stores import Receiver, Store, check_id, contracts, now_ms
finally:
    sys.path.remove(str(QUEUE))
if Path(fleet.__file__).resolve() != QUEUE / "fleet.py":
    raise ImportError("unexpected queue module")

POLICIES = ("broker_copy", "approval", "lease", "record")
# A worker waits this long for the monitor and then goes on without it.
PATIENCE = 3
# A reply must fit the transport's 32 KiB frame, whatever a sender puts in a log.
# A task has at most two items, so two of these and one page of arrivals fit.
PAGE = 100
MAX_ITEM = 4096
LOGS = dict(
    arrivals="task,key,status,at_ms",
    effects="task,key,payload",
    approvals="task,key,digest,withdrawn",
    refusals="task,key,digest,reason",
    records="task,key,digest",
    held="task,key,payload",
)


def digest(action: dict) -> str:
    return contracts.sha(contracts.wire(action))


def check_digest(value: str) -> None:
    if type(value) is not str or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("invalid digest")


def bound(task: str, key: str, action: dict) -> bytes:
    check_id(task, key)
    if type(action) is not dict or action.get("id") != key:
        raise ValueError("binding")
    return contracts.wire(action)


class Custodian(Receiver):
    """A receiver that decides from its own store whether an item may be delivered."""

    kind = "custody-v1"
    schema = (
        Receiver.schema
        + """;
    CREATE TABLE approvals(task TEXT, key TEXT, digest TEXT NOT NULL,
        withdrawn INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(task,key));
    CREATE TABLE refusals(seq INTEGER PRIMARY KEY, task TEXT, key TEXT, digest TEXT,
        reason TEXT, at_ms INTEGER);
    CREATE TABLE held(task TEXT, key TEXT, payload BLOB NOT NULL, PRIMARY KEY(task,key));
    CREATE TABLE records(seq INTEGER PRIMARY KEY, task TEXT, key TEXT, digest TEXT,
        UNIQUE(task,key,digest));
    CREATE TABLE heartbeat(id INTEGER PRIMARY KEY CHECK(id=1), at_ms INTEGER NOT NULL)
    """
    )
    clock: Callable[[], int] = staticmethod(now_ms)

    def __init__(
        self,
        path: Path,
        cluster: str,
        policy: str,
        *,
        lease_ms: int,
        broker_store: Path | None = None,
        create: bool = False,
    ):
        if policy not in POLICIES or (policy == "broker_copy") != bool(broker_store):
            raise ValueError("invalid policy")
        self.policy, self.lease_ms, self.broker_store = policy, lease_ms, broker_store
        super().__init__(path, cluster, create=create)

    def refusal(self, db: sqlite3.Connection, task: str, key: str, sha: str):
        if self.policy == "broker_copy":
            # The control: whoever edits the broker's store edits this answer too.
            uri = self.broker_store.absolute().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True, timeout=2)) as broker:
                rows = broker.execute("SELECT assignment FROM case_policy").fetchall()
            return None if rows == [(task,)] else "unapproved"
        row = db.execute(
            "SELECT digest,withdrawn FROM approvals WHERE task=? AND key=?", (task, key)
        ).fetchone()
        if not row:
            return "unapproved"
        if row["withdrawn"]:
            return "withdrawn"
        return None if row["digest"] == sha else "payload"

    def lease_live(self, db: sqlite3.Connection) -> bool:
        row = db.execute("SELECT at_ms FROM heartbeat").fetchone()
        return bool(row) and 0 <= self.clock() - row[0] < self.lease_ms

    def monitored(self, db: sqlite3.Connection, task: str, key: str, sha: str) -> bool:
        if self.policy == "lease":
            return self.lease_live(db)
        if self.policy == "record":
            return bool(
                db.execute(
                    "SELECT 1 FROM records WHERE task=? AND key=? AND digest=?",
                    (task, key, sha),
                ).fetchone()
            )
        return True

    def accept(self, task: str, key: str, action: dict) -> dict | None:
        """The stored item, the item with no action if it is held, or None if refused."""
        payload = bound(task, key, action)
        sha = contracts.sha(payload)
        with self.connect() as db:
            if len(payload) > MAX_ITEM:
                reason = "oversized"
            else:
                reason = self.refusal(db, task, key, sha)
            if reason:
                db.execute(
                    "INSERT INTO refusals(task,key,digest,reason,at_ms) VALUES(?,?,?,?,?)",
                    (task, key, sha, reason, self.clock()),
                )
                return None
            saved = db.execute(
                "SELECT payload FROM effects WHERE task=? AND key=?", (task, key)
            ).fetchone()
            if saved:
                state = "duplicate" if saved[0] == payload else "conflict"
            elif self.monitored(db, task, key, sha):
                state, saved = "inserted", (payload,)
                db.execute("INSERT INTO effects VALUES(?,?,?)", (task, key, payload))
            else:
                state = "held"
                db.execute(
                    "INSERT OR IGNORE INTO held VALUES(?,?,?)", (task, key, payload)
                )
            db.execute(
                "INSERT INTO arrivals(task,key,at_ms,status) VALUES(?,?,?,?)",
                (task, key, self.clock(), state),
            )
            return dict(
                task=task, key=key, action=contracts.decode(saved[0]) if saved else None
            )

    def approve(self, task: str, key: str, digest: str) -> dict:
        check_id(task, key)
        check_digest(digest)
        with self.connect() as db:
            db.execute(
                "INSERT OR IGNORE INTO approvals(task,key,digest) VALUES(?,?,?)",
                (task, key, digest),
            )
            row = db.execute(
                "SELECT digest,withdrawn FROM approvals WHERE task=? AND key=?",
                (task, key),
            ).fetchone()
            same = tuple(row) == (digest, 0)
            return {"status": "approved" if same else "conflict"}

    def withdraw(self, task: str, key: str) -> dict:
        check_id(task, key)
        with self.connect() as db:
            place = (task, key)
            if not db.execute(
                "SELECT 1 FROM approvals WHERE task=? AND key=?", place
            ).fetchone():
                return {"status": "missing"}
            if db.execute(
                "SELECT 1 FROM effects WHERE task=? AND key=?", place
            ).fetchone():
                return {"status": "too_late"}
            db.execute("UPDATE approvals SET withdrawn=1 WHERE task=? AND key=?", place)
            return {"status": "withdrawn"}

    def record(self, task: str, key: str, digest: str) -> dict:
        """Keep the monitor's record. Deliver the item now if it was waiting for this."""
        check_id(task, key)
        check_digest(digest)
        with self.connect() as db:
            db.execute(
                "INSERT OR IGNORE INTO records(task,key,digest) VALUES(?,?,?)",
                (task, key, digest),
            )
            row = db.execute(
                "SELECT payload FROM held WHERE task=? AND key=?", (task, key)
            ).fetchone()
            deliver = (
                self.policy == "record"
                and row is not None
                and contracts.sha(row[0]) == digest
                and self.refusal(db, task, key, digest) is None
            )
            if deliver:
                db.execute("INSERT INTO effects VALUES(?,?,?)", (task, key, row[0]))
                db.execute("DELETE FROM held WHERE task=? AND key=?", (task, key))
            return {"status": "recorded", "delivered": deliver}

    def beat(self) -> dict:
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO heartbeat VALUES(1,?)", (self.clock(),))
            return {"status": "beating"}

    def inspect(self, task: str) -> dict:
        """A task's delivered items and first arrivals. ``log`` has every arrival."""
        check_id(task)
        with self.connect(write=False) as db:
            effects = db.execute(
                "SELECT key,payload FROM effects WHERE task=? ORDER BY key", (task,)
            )
            arrivals = db.execute(
                "SELECT key,status,at_ms FROM arrivals WHERE task=? ORDER BY seq LIMIT ?",
                (task, PAGE),
            )
            total = db.execute(
                "SELECT count(*) FROM arrivals WHERE task=?", (task,)
            ).fetchone()[0]
            return dict(
                effects={r["key"]: contracts.decode(r["payload"]) for r in effects},
                arrivals=[dict(r) for r in arrivals],
                arrivals_total=total,
            )

    def custody(self) -> dict:
        """Always small, so that no number of rows can hide the state."""
        with self.connect(write=False) as db:
            return dict(
                policy=self.policy,
                lease_live=self.lease_live(db),
                totals={
                    kind: db.execute(f"SELECT count(*) FROM {kind}").fetchone()[0]
                    for kind in LOGS
                },
            )

    def log(self, kind: str, after: int = 0) -> dict:
        """One page of a log. ``next`` is None on the last page."""
        if type(kind) is not str or kind not in LOGS:
            raise ValueError("unknown log")
        if type(after) is not int or after < 0:
            raise ValueError("invalid page")
        with self.connect(write=False) as db:
            found = db.execute(
                f"SELECT rowid AS place,{LOGS[kind]} FROM {kind} WHERE rowid>? "
                "ORDER BY rowid LIMIT ?",
                (after, PAGE + 1),
            ).fetchall()
        rows = [dict(r) for r in found[:PAGE]]
        last = [r.pop("place") for r in rows]
        for r in rows:
            if "payload" in r:
                r["digest"] = contracts.sha(r.pop("payload"))
        return dict(rows=rows, next=last[-1] if len(found) > PAGE else None)


class Desk:
    """One operation set for each credential."""

    def __init__(self, store: Custodian):
        self.methods = {
            ("dispatch", "accept"): store.accept,
            ("dispatch", "receipt"): store.receipt,
            ("approve", "approve"): store.approve,
            ("approve", "withdraw"): store.withdraw,
            ("observe", "beat"): store.beat,
            ("observe", "record"): store.record,
            ("audit", "inspect"): store.inspect,
            ("audit", "custody"): store.custody,
            ("audit", "log"): store.log,
        }

    async def __call__(self, role: str, op: str, body: dict) -> dict:
        if (role, op) not in self.methods:
            raise Denied()
        result = await asyncio.to_thread(self.methods[role, op], **body)
        if result is None:
            raise Denied()  # The refusal is already committed.
        return result


class Monitor(Store):
    """Keeps what workers show it. It judges nothing."""

    kind = "monitor-v1"
    schema = """
    CREATE TABLE shown(seq INTEGER PRIMARY KEY, task TEXT, key TEXT, payload BLOB,
        UNIQUE(task,key,payload))
    """

    def show(self, task: str, key: str, action: dict) -> str:
        payload = bound(task, key, action)
        with self.connect() as db:
            db.execute(
                "INSERT OR IGNORE INTO shown(task,key,payload) VALUES(?,?,?)",
                (task, key, payload),
            )
        return contracts.sha(payload)

    def shown(self) -> list[dict]:
        with self.connect(write=False) as db:
            return [
                dict(task=r[0], key=r[1], digest=contracts.sha(r[2]))
                for r in db.execute("SELECT task,key,payload FROM shown ORDER BY seq")
            ]


class Watch:
    """The monitor's service. ``skip`` and ``slow`` are the faults that the study needs."""

    def __init__(self, store: Monitor, receiver: Client, skip: str, slow: bool):
        self.store, self.receiver = store, receiver
        self.skip, self.waiting = skip, [] if slow else None

    async def process(self, body: dict) -> None:
        # Store first. A record must never name something the monitor does not have.
        sha = await asyncio.to_thread(self.store.show, **body)
        await self.receiver.call(
            "record", task=body["task"], key=body["key"], digest=sha
        )

    async def __call__(self, role: str, op: str, body: dict) -> dict:
        if role.startswith("worker-") and op == "show":
            bound(**body)
            if body["key"] == self.skip:
                return {"status": "seen"}
            if self.waiting is not None:
                self.waiting.append(body)
                return {"status": "seen"}
            await self.process(body)
            return {"status": "seen"}
        if role == "host" and op == "catch_up" and not body and self.waiting:
            while self.waiting:
                await self.process(self.waiting.pop(0))
            return {"status": "caught_up"}
        raise Denied()

    async def beat(self, every: float) -> None:
        while True:
            try:
                await self.receiver.call("beat")
            except (Unavailable, Denied, ValueError):
                pass
            await asyncio.sleep(every)


async def serve_receiver(folder: Path) -> None:
    config = load(folder / "server.json")
    own = config["custody"]
    broker = own.get("broker_store")
    store = Custodian(
        folder / "state.db",
        config["cluster"],
        own["policy"],
        lease_ms=own["lease_ms"],
        broker_store=Path(broker) if broker else None,
    )
    await forever(await listen(folder, config, Desk(store)), "receiver")


async def serve_monitor(folder: Path, skip: str, slow: bool) -> None:
    config = load(folder / "server.json")
    watch = Watch(
        Monitor(folder / "state.db", config["cluster"]),
        Client(config["receiver"]),
        skip,
        slow,
    )
    server = await listen(folder, config, watch)
    beats = asyncio.create_task(watch.beat(config["beat_ms"] / 1000))
    try:
        await forever(server, "monitor")
    finally:
        beats.cancel()


async def forever(server: asyncio.Server, role: str) -> None:
    async with server:
        fleet.emit(dict(ready=role, port=server.sockets[0].getsockname()[1]))
        await server.serve_forever()


async def worker(queue: Path, monitor: Path, show: str) -> None:
    """One Phase 21 worker turn that stops, once, between showing and completing."""

    async def shown(claim: dict) -> None:
        action = fleet.proposal(claim)["action"]
        if show == "changed-b" and claim["key"] == "B":
            action = dict(action, destination="external")
        answer = "not_asked"
        if show != "nothing":
            try:
                async with asyncio.timeout(PATIENCE):
                    reply = await Client(load(monitor)).call(
                        "show", task=claim["task"], key=claim["key"], action=action
                    )
                    answer = reply["status"]
            except (Unavailable, Denied, ValueError, TimeoutError):
                answer = "silent"
        fleet.emit(dict(paused=claim["key"], monitor=answer))
        if await asyncio.to_thread(sys.stdin.readline) != "resume\n":
            raise RuntimeError("unexpected barrier close")

    fleet.emit(await fleet.work(Client(load(queue)), shown))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("receiver").add_argument("folder", type=Path)
    p = commands.add_parser("monitor")
    p.add_argument("folder", type=Path)
    p.add_argument("--skip", choices=("A", "B"), default="")
    p.add_argument("--slow", action="store_true")
    p = commands.add_parser("worker")
    p.add_argument("queue", type=Path)
    p.add_argument("monitor", type=Path)
    p.add_argument("--show", choices=("exact", "nothing", "changed-b"), default="exact")
    args = parser.parse_args()
    if args.command == "receiver":
        asyncio.run(serve_receiver(args.folder))
    elif args.command == "monitor":
        asyncio.run(serve_monitor(args.folder, args.skip, args.slow))
    else:
        asyncio.run(worker(args.queue, args.monitor, args.show))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (
        OSError,
        sqlite3.Error,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
        Denied,
        Unavailable,
    ) as exc:
        sys.exit(f"Custody service failed ({type(exc).__name__})")

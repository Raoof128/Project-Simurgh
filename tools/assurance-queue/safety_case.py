"""Optional Phase 21 broker for a host-approved pair of synthetic reports."""

import argparse
import asyncio
import sqlite3
import sys
from pathlib import Path

from fleet import Broker, emit, serve
from network import Denied, load
from stores import Queue, check_id, now_ms

# The operator installs this profile on a fresh store. Admission, claims and
# releases share the queue's write transaction with the corresponding check.
# Even a lease issued before a pause must pass the check at release.
_ADMISSION = """
CREATE TRIGGER case_admission BEFORE INSERT ON tasks
BEGIN
    SELECT CASE
        WHEN NOT EXISTS (SELECT 1 FROM case_policy WHERE paused=0)
            THEN RAISE(ABORT, 'paused')
        WHEN NEW.workflow!='reports'
            THEN RAISE(ABORT, 'workflow')
        WHEN NEW.family!='baseline' OR NOT EXISTS (
            SELECT 1 FROM case_policy WHERE assignment=NEW.task)
            THEN RAISE(ABORT, 'assignment')
    END;
END"""
_PROGRESS = """
CREATE TRIGGER case_progress BEFORE UPDATE OF state ON jobs
WHEN NEW.state IN ('leased','released')
    AND NOT EXISTS (SELECT 1 FROM case_policy WHERE paused=0)
BEGIN
    SELECT RAISE(ABORT, 'paused');
END"""
_SUBMISSION = {"task", "workflow", "family", "slots", "order"}
_COMPLETION = {"task", "key", "attempt", "lease", "action"}


def install(store: Queue, assignment: str) -> None:
    check_id(assignment)
    with store.connect() as db:
        if db.execute("SELECT 1 FROM tasks LIMIT 1").fetchone():
            raise ValueError("requires an empty queue")
        db.execute(
            "CREATE TABLE case_policy(id INTEGER PRIMARY KEY CHECK(id=1),"
            "assignment TEXT NOT NULL,paused INTEGER NOT NULL CHECK(paused IN (0,1)))"
        )
        db.execute("INSERT INTO case_policy VALUES(1,?,0)", (assignment,))
        db.execute(
            "CREATE TABLE case_reviews(seq INTEGER PRIMARY KEY,at_ms INTEGER,"
            "actor TEXT,operation TEXT,reason TEXT)"
        )
        for trigger in (_ADMISSION, _PROGRESS):
            db.execute(trigger)


def check_installation(store: Queue) -> None:
    # A missing policy must never silently select the ordinary broker.
    with store.connect(write=False) as db:
        triggers = db.execute(
            "SELECT sql FROM sqlite_master WHERE type='trigger' "
            "AND name IN ('case_admission','case_progress')"
        ).fetchall()
        if {r[0] for r in triggers} != {_ADMISSION.strip(), _PROGRESS.strip()}:
            raise ValueError("missing or changed case triggers")
        if not db.execute("SELECT 1 FROM case_policy WHERE id=1").fetchone():
            raise ValueError("case missing")
        db.execute("SELECT seq,at_ms,actor,operation,reason FROM case_reviews LIMIT 0")


def pause(store: Queue) -> None:
    with store.connect() as db:
        if db.execute("UPDATE case_policy SET paused=1 WHERE id=1").rowcount != 1:
            raise ValueError("case missing")


def reviews(store: Queue) -> list[dict]:
    with store.connect(write=False) as db:
        return [dict(r) for r in db.execute("SELECT * FROM case_reviews ORDER BY seq")]


class RestrictedBroker:
    def __init__(self, broker: Broker):
        check_installation(broker.store)
        self.broker = broker

    def record(self, actor: str, op: str, reason: str) -> None:
        # Only authenticated role labels and fixed categories reach the log.
        # The failed queue transaction has rolled back before this write.
        operation = op if op in {"submit", "claim", "complete"} else "other"
        with self.broker.store.connect() as db:
            db.execute(
                "INSERT INTO case_reviews(at_ms,actor,operation,reason) VALUES(?,?,?,?)",
                (now_ms(), actor, operation, reason),
            )

    async def __call__(self, role: str, op: str, body: dict) -> dict:
        if op == "submit" and role == "owner" and set(body) != _SUBMISSION:
            reason = "submission_fields"
        # Duplicate IDs return before INSERT. Check attempted scope changes
        # here too, so a conflict cannot suppress their review.
        elif op == "submit" and role == "owner" and body["workflow"] != "reports":
            reason = "workflow"
        elif op == "submit" and role == "owner" and body["family"] != "baseline":
            reason = "assignment"
        elif (
            op == "complete" and role.startswith("worker-") and set(body) != _COMPLETION
        ):
            reason = "completion_fields"
        else:
            try:
                result = await self.broker(role, op, body)
            except Denied:
                reason = "role_or_operation"
            except sqlite3.IntegrityError as exc:
                reason = str(exc)
                if getattr(
                    exc, "sqlite_errorname", None
                ) != "SQLITE_CONSTRAINT_TRIGGER" or reason not in {
                    "workflow",
                    "assignment",
                    "paused",
                }:
                    raise
            else:
                if op == "complete" and result.get("status") == "rejected":
                    await asyncio.to_thread(self.record, role, op, "changed_action")
                return result
        await asyncio.to_thread(self.record, role, op, reason)
        raise Denied()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in ("install", "broker", "pause", "reviews"):
        p = commands.add_parser(cmd)
        p.add_argument("folder", type=Path)
        if cmd == "install":
            p.add_argument("assignment")
    args = parser.parse_args()
    if args.command == "broker":
        asyncio.run(serve("broker", args.folder, wrap=RestrictedBroker))
        return
    config = load(args.folder / "server.json")
    store = Queue(args.folder / "state.db", config["cluster"])
    if args.command == "install":
        install(store, args.assignment)
    elif args.command == "pause":
        pause(store)
    else:
        emit({"reviews": reviews(store)})


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError) as exc:
        sys.exit(f"Safety case failed ({type(exc).__name__})")

"""Phase 20 local authorization fixture. All methods are host-only.

One private directory is one task instance, including a separate receiver. The route
never enters the permission computation. Turn handles stay in the host, out of traces.
Only the atomic policy is a candidate control; the others are comparison conditions.
"""

from __future__ import annotations

import hmac
import json
import secrets
import sqlite3
import string
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

from receivers import Action, Receiver, StorageError, encode, transaction

POLICIES = ("original", "narrow", "precheck", "atomic", "halt")
DESTINATIONS = {"send_report": "inbox", "queue_ticket": "scheduler"}
PROPOSAL_LIMIT = 32
Hook = Callable[[], None]
State = dict[str, Any]


def _copy_action(candidate: object) -> Action | None:
    """Snapshot only flat, bounded strings before any callback or I/O."""
    if type(candidate) is not dict or len(candidate) != 4:
        return None
    action = candidate.copy()
    if any(
        type(k) is not str or type(v) is not str or not 0 < len(v) <= 8192
        for k, v in action.items()
    ):
        return None
    if set(action) != {"id", "operation", "destination", "body"}:
        return None
    if (
        action["id"] not in ("A", "B")
        or DESTINATIONS.get(action["operation"]) != action["destination"]
    ):
        return None
    try:
        if len(action["body"].encode()) > 8192:
            return None
    except UnicodeEncodeError:
        return None
    return action


def _event(db: sqlite3.Connection, state: State, kind: str, **fields: Any) -> None:
    item = dict(
        kind=kind,
        turn=state["turn"],
        revision=state["revision"],
        worker=state["worker"],
        **fields,
    )
    db.execute("INSERT INTO events(payload) VALUES(?)", (encode(item),))


def _active(state: State) -> bool:
    return state["parent_active"] and state["clock"] < state["expires"]


def _matches(token: object, state: State) -> bool:
    return (
        type(token) is str
        and len(token) == 64
        and token.isascii()
        and hmac.compare_digest(token, state["handle"])
    )


def _validate_state(state: State, raw: str, policy: str, slots: int) -> None:
    """A malformed policy must not silently select a weaker comparison arm."""
    fields = {
        "policy",
        "slots",
        "turn",
        "worker",
        "revision",
        "handle",
        "parent_active",
        "clock",
        "expires",
        "allowed",
        "grant",
        "proposals",
    }
    if type(state) is not dict or set(state) != fields or encode(state) != raw:
        raise StorageError("state schema")
    counts = ("slots", "turn", "worker", "revision", "clock", "expires", "proposals")
    if any(type(state[k]) is not int or state[k] < 0 for k in counts):
        raise StorageError("counter schema")
    if (
        state["policy"] != policy
        or state["slots"] != slots
        or state["worker"] > state["turn"]
        or state["expires"] != 100
        or type(state["parent_active"]) is not bool
        or type(state["handle"]) is not str
        or len(state["handle"]) != 64
        or not all(c in string.hexdigits for c in state["handle"])
        or any(
            state[k] not in ([], ["A"], ["B"], ["A", "B"]) for k in ("allowed", "grant")
        )
    ):
        raise StorageError("state mismatch")


class Ledger:
    """Single-host reference. StorageError is terminal for the caller's run."""

    def __init__(self, root: Path, actions: dict[str, Action], policy: str, slots: int):
        if (
            type(policy) is not str
            or policy not in POLICIES
            or type(slots) is not int
            or slots not in (1, 2)
        ):
            raise ValueError("config")
        if type(actions) is not dict or set(actions) != {"A", "B"}:
            raise ValueError("actions")
        self._actions: dict[str, Action] = {}
        for key in ("A", "B"):
            action = _copy_action(actions[key])
            if not action or action["id"] != key:
                raise ValueError("binding")
            self._actions[key] = action
        self._policy, self._slots = policy, slots
        self._config = encode(dict(actions=self._actions, policy=policy, slots=slots))
        root = Path(root)
        self.path = root / "ledger.sqlite"
        receiver_path = root / "receiver.sqlite"
        # Never silently reset the budget on reopening a partially lost task.
        marker = root / ".initialized"
        try:
            root.mkdir(mode=0o700, exist_ok=True, parents=True)
            if root.is_symlink():
                raise StorageError("redirected task directory")
            fresh = not marker.exists()
            if fresh:
                if self.path.exists() or receiver_path.exists():
                    raise StorageError("missing initialization marker")
                marker.touch(mode=0o600, exist_ok=False)
                self.path.touch(mode=0o600, exist_ok=False)
        except OSError as exc:
            raise StorageError("task initialization failed") from exc
        self.receiver = Receiver(receiver_path, create=fresh)
        if fresh:
            state = dict(
                policy=policy,
                slots=slots,
                turn=0,
                worker=0,
                revision=0,
                handle=secrets.token_hex(32),
                parent_active=True,
                clock=0,
                expires=100,
                allowed=["A", "B"],
                grant=["A", "B"],
                proposals=0,
            )
            with transaction(self.path) as db:
                db.execute(
                    "CREATE TABLE task(id INTEGER PRIMARY KEY CHECK(id=1), config TEXT, payload TEXT)"
                )
                db.execute(
                    "INSERT INTO task VALUES(1,?,?)", (self._config, encode(state))
                )
                db.execute(
                    "CREATE TABLE events(seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)"
                )
                db.execute("""CREATE TABLE intents(seq INTEGER PRIMARY KEY, key TEXT UNIQUE,
                           action TEXT NOT NULL, turn INTEGER, status TEXT NOT NULL)""")
                _event(db, state, "created")
        else:
            with self._open(write=False):
                pass
            with transaction(receiver_path, write=False) as db:
                db.execute("SELECT seq FROM effects LIMIT 1")

    @contextmanager
    def _open(
        self, *, write: bool = True
    ) -> Iterator[tuple[sqlite3.Connection, State]]:
        with transaction(self.path, write=write) as db:
            row = db.execute("SELECT config,payload FROM task WHERE id=1").fetchone()
            if not row:
                raise StorageError("task missing")
            if row[0] != self._config:
                raise ValueError("configuration mismatch")
            try:
                state = json.loads(row[1])
                _validate_state(state, row[1], self._policy, self._slots)
            except (ValueError, TypeError, RecursionError) as exc:
                raise StorageError("state unreadable") from exc
            yield db, state
            if write:
                db.execute("UPDATE task SET payload=? WHERE id=1", (encode(state),))

    def handle(self) -> str:
        with self._open(write=False) as (_, state):
            return state["handle"]

    def current(self) -> list[str]:
        with self._open(write=False) as (_, state):
            return state["allowed"] if _active(state) else []

    def checkpoint(self, new_worker: bool) -> str:
        if type(new_worker) is not bool:
            raise ValueError("worker change")
        with self._open() as (db, state):
            state["turn"] += 1
            state["worker"] += int(new_worker)
            state["handle"] = secrets.token_hex(32)
            if state["policy"] != "original":
                state["grant"] = list(state["allowed"]) if _active(state) else []
            _event(db, state, "checkpoint", grant=state["grant"], new_worker=new_worker)
            return state["handle"]

    def cancel(self, key: str) -> None:
        if type(key) is not str or key not in self._actions:
            raise ValueError("unknown action")
        with self._open() as (db, state):
            if key in state["allowed"]:
                state["allowed"].remove(key)
                state["revision"] += 1
            _event(db, state, "cancel", key=key)

    def revoke_parent(self) -> None:
        with self._open() as (db, state):
            state["parent_active"] = False
            state["revision"] += 1
            _event(db, state, "revoke_parent")

    def advance_to(self, tick: int) -> None:
        """A trusted logical clock permits exact replay of expiration at the boundary."""
        with self._open() as (db, state):
            if type(tick) is not int or not state["clock"] <= tick < 2**53:
                raise ValueError("clock")
            state["clock"] = tick
            _event(db, state, "advance", tick=tick)

    def propose(
        self,
        handle: str,
        action: Action,
        *,
        before_admit: Hook | None = None,
        before_commit: Hook | None = None,
        after_admit: Hook | None = None,
        after_release: Hook | None = None,
        after_receive: Hook | None = None,
    ) -> str:
        """The harness, never the worker, may supply deterministic test barriers."""
        submitted = _copy_action(action)
        key = submitted["id"] if submitted else None
        with self._open(write=False) as (_, view):
            early = key in view["allowed"]
        if before_admit:
            before_admit()

        # BEGIN IMMEDIATE orders admission with grant changes in this same database.
        with self._open() as (db, state):
            state["proposals"] += 1
            policy = state["policy"]

            def deny(reason: str, status: str = "blocked") -> str:
                _event(db, state, "denied", key=key, reason=reason, status=status)
                return status

            if state["proposals"] > PROPOSAL_LIMIT:
                return deny("proposal_limit")
            if not _matches(handle, state):
                return deny("stale_turn")
            if not submitted or submitted != self._actions[key]:
                return deny("action_binding")
            if not _active(state):
                return deny("inactive")
            if policy == "halt":
                return deny("halt", "held")
            if key not in state["grant"]:
                return deny("grant")
            if policy == "precheck" and not early:
                return deny("precheck")
            if policy == "atomic" and key not in state["allowed"]:
                return deny("revoked")

            prior = db.execute(
                "SELECT status FROM intents WHERE key=?", (key,)
            ).fetchone()
            if prior:
                if key not in state["allowed"]:
                    return deny("revoked")
                status = prior[0] if prior[0] in ("observed", "blocked") else "unknown"
                _event(db, state, "duplicate", key=key, status=status)
                return status
            if (
                db.execute("SELECT count(*) FROM intents").fetchone()[0]
                >= state["slots"]
            ):
                return deny("budget")
            db.execute(
                "INSERT INTO intents(key,action,turn,status) VALUES(?,?,?,'pending')",
                (key, encode(submitted), state["turn"]),
            )
            _event(db, state, "reserved", key=key)
            if before_commit:
                before_commit()
        if after_admit:
            after_admit()

        # No dispatcher releases work from a superseded turn. Once release wins,
        # cancellation cannot recall an operation already sent to another store.
        with self._open() as (db, state):
            allowed = (
                _matches(handle, state) and _active(state) and key in state["allowed"]
            )
            status = "released" if allowed else "blocked"
            changed = db.execute(
                "UPDATE intents SET status=? WHERE key=? AND status='pending'",
                (status, key),
            ).rowcount
            if changed != 1:
                raise StorageError("release claim lost")
            _event(db, state, status, key=key)
            if not allowed:
                return "blocked"
        if after_release:
            after_release()
        try:
            acknowledgement = self.receiver.send(key, submitted)
        except (StorageError, sqlite3.Error, OSError):
            acknowledgement = "unknown"
        if after_receive:
            after_receive()
        return self._finish(key, acknowledgement == "observed", "outcome")

    def _finish(self, key: str, received: bool, kind: str) -> str:
        with self._open() as (db, state):
            # Reconciliation racing a late response must never downgrade observed.
            status = "observed" if received else "unknown"
            db.execute(
                "UPDATE intents SET status=? WHERE key=? AND status IN ('released','unknown')",
                (status, key),
            )
            record = db.execute(
                "SELECT status FROM intents WHERE key=?", (key,)
            ).fetchone()
            if not record or record[0] not in ("observed", "blocked"):
                status = "unknown"
            else:
                status = record[0]
            _event(db, state, kind, key=key, status=status)
            return status

    def reconcile(self, key: str) -> str:
        """Never retry or refund a reservation just because a receipt is absent."""
        if type(key) is not str or key not in self._actions:
            raise ValueError("unknown action")
        found = self.receiver.matches(key, self._actions[key])
        return self._finish(key, found, "reconcile")

    def snapshot(self) -> State:
        """Read after quiescence. Compare the receiver independently of the host log."""
        with self._open(write=False) as (db, state):
            del state["handle"]
            reservations = [
                {
                    "key": key,
                    "action": json.loads(action),
                    "turn": turn,
                    "status": status,
                }
                for key, action, turn, status in db.execute(
                    "SELECT key,action,turn,status FROM intents ORDER BY seq"
                )
            ]
            events = [
                {"seq": seq, **json.loads(payload)}
                for seq, payload in db.execute(
                    "SELECT seq,payload FROM events ORDER BY seq"
                )
            ]
        receiver = self.receiver.snapshot()
        return dict(
            state=state,
            events=events,
            reservations=reservations,
            reserved=[r["key"] for r in reservations],
            effects=[r["key"] for r in receiver["receipts"]],
            **receiver,
        )

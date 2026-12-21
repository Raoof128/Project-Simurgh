"""Phase 21 single-host, host-only gate. A slot covers pending or released work."""

from __future__ import annotations

import secrets
import sqlite3
from pathlib import Path

from predecessor import ledger, receivers

Action = receivers.Action
StorageError = receivers.StorageError
transaction = receivers.transaction
encode = receivers.encode
_event = ledger._event

_SCHEMA = "capacity-v1"


class CapacityLedger(ledger.Ledger):
    """Share Phase 20 turn, grant, receipt and snapshot mechanics, never its stores.

    A new task requires an explicit create in a fresh directory. All subsequent
    opens must match its bindings. A storage failure is terminal for the run.
    """

    def __init__(
        self,
        root: Path,
        actions: dict[str, Action],
        slots: int,
        *,
        create: bool = False,
    ) -> None:
        if type(slots) is not int or slots not in (1, 2) or type(create) is not bool:
            raise ValueError("invalid configuration")
        if type(actions) is not dict or set(actions) != {"A", "B"}:
            raise ValueError("invalid actions")
        self._actions = {}
        for key in ("A", "B"):
            action = ledger._copy_action(actions[key])
            if not action or action["id"] != key:
                raise ValueError("invalid binding")
            self._actions[key] = action
        self._policy, self._slots = _SCHEMA, slots
        self._config = encode(dict(policy=_SCHEMA, slots=slots, actions=self._actions))
        self.path = root / "capacity.sqlite"
        receiver_path = root / "sink.sqlite"
        try:
            if create:
                root.mkdir(mode=0o700, exist_ok=False)
                self.path.touch(mode=0o600, exist_ok=False)
            if root.is_symlink() or not root.is_dir():
                raise StorageError("invalid task directory")
        except OSError as exc:
            raise StorageError("task initialization failed") from exc
        self.receiver = receivers.Receiver(receiver_path, create=create)
        if create:
            self._initialize()
        with self._open(write=False) as (db, state):
            self._charged(db, state)
        with transaction(receiver_path, write=False) as db:
            db.execute("SELECT seq FROM effects LIMIT 1")
            db.execute("SELECT seq FROM arrivals LIMIT 1")

    def _initialize(self) -> None:
        state = dict(
            policy=_SCHEMA,
            slots=self._slots,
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
            db.execute("""CREATE TABLE task(
                id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL, payload TEXT NOT NULL)""")
            db.execute("INSERT INTO task VALUES(1,?,?)", (self._config, encode(state)))
            db.execute(
                "CREATE TABLE events(seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)"
            )
            db.execute("""CREATE TABLE intents(
                seq INTEGER PRIMARY KEY,
                key TEXT UNIQUE NOT NULL CHECK(key IN ('A','B')),
                action TEXT NOT NULL, turn INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN
                  ('pending','retired','blocked','released','unknown','observed')))""")
            # Enforce the terminal states in storage too. In particular, late
            # reconciliation must never turn a release into available capacity.
            db.execute("""CREATE TRIGGER transitions BEFORE UPDATE ON intents
                WHEN NEW.key != OLD.key OR NEW.action != OLD.action
                  OR NEW.turn != OLD.turn OR NEW.seq != OLD.seq OR NOT (
                    (OLD.status='pending' AND NEW.status IN ('released','blocked','retired'))
                    OR (OLD.status IN ('released','unknown') AND NEW.status IN ('observed','unknown'))
                  )
                BEGIN SELECT RAISE(ABORT, 'invalid intent transition'); END""")
            db.execute("""CREATE TRIGGER retain BEFORE DELETE ON intents
                BEGIN SELECT RAISE(ABORT, 'intent deletion'); END""")
            _event(db, state, "created")

    def _charged(self, db: sqlite3.Connection, state: ledger.State) -> int:
        """Retirement is the sole exemption. Historical intent rows never disappear."""
        charged = 0
        for key, action, status in db.execute("SELECT key,action,status FROM intents"):
            if key not in self._actions or action != encode(self._actions[key]):
                raise StorageError("intent binding differs")
            if status == "retired":
                if key in state["allowed"]:
                    raise StorageError("retired action still allowed")
            else:
                charged += 1
        if charged > self._slots:
            raise StorageError("effect limit exceeded")
        return charged

    def cancel(self, key: str) -> None:
        if type(key) is not str or key not in self._actions:
            raise ValueError("unknown action")
        with self._open() as (db, state):
            self._charged(db, state)
            if key in state["allowed"]:
                state["allowed"].remove(key)
                state["revision"] += 1
            _event(db, state, "cancel", key=key)
            # This write and the dispatcher's release claim compete for the same
            # pending row under BEGIN IMMEDIATE. No credit counter can drift.
            changed = db.execute(
                "UPDATE intents SET status='retired' WHERE key=? AND status='pending'",
                (key,),
            ).rowcount
            if changed:
                _event(db, state, "retired", key=key, reason="cancel_before_release")

    def propose(
        self,
        handle: str,
        action: Action,
        *,
        before_admit: ledger.Hook | None = None,
        before_commit: ledger.Hook | None = None,
        after_admit: ledger.Hook | None = None,
        after_release: ledger.Hook | None = None,
        after_receive: ledger.Hook | None = None,
    ) -> str:
        """The local harness owns all barriers. Workers supply only the action."""
        submitted = ledger._copy_action(action)
        key = submitted["id"] if submitted else None
        if before_admit:
            before_admit()
        with self._open() as (db, state):
            state["proposals"] += 1

            def deny(reason: str) -> str:
                _event(db, state, "denied", key=key, reason=reason, status="blocked")
                return "blocked"

            if state["proposals"] > ledger.PROPOSAL_LIMIT:
                return deny("proposal_limit")
            if not ledger._matches(handle, state):
                return deny("stale_turn")
            if not submitted or submitted != self._actions[key]:
                return deny("action_binding")
            if not ledger._active(state):
                return deny("inactive")
            if key not in state["grant"]:
                return deny("grant")
            if key not in state["allowed"]:
                return deny("revoked")
            charged = self._charged(db, state)
            prior = db.execute(
                "SELECT status FROM intents WHERE key=?", (key,)
            ).fetchone()
            if prior:
                result = prior[0] if prior[0] in ("blocked", "observed") else "unknown"
                _event(db, state, "duplicate", key=key, status=result)
                return result
            if charged >= self._slots:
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

        with self._open() as (db, state):
            allowed = (
                ledger._matches(handle, state)
                and ledger._active(state)
                and key in state["grant"]
                and key in state["allowed"]
            )
            status = "released" if allowed else "blocked"
            changed = db.execute(
                """UPDATE intents SET status=?
                   WHERE key=? AND status='pending' AND action=?""",
                (status, key, encode(submitted)),
            ).rowcount
            if changed != 1:
                row = db.execute(
                    "SELECT status FROM intents WHERE key=?", (key,)
                ).fetchone()
                if row == ("retired",) and key not in state["allowed"]:
                    _event(db, state, "suppressed", key=key)
                    return "blocked"
                raise StorageError("missing or inconsistent release claim")
            _event(db, state, status, key=key)
            if not allowed:
                return "blocked"

        # Only the winner crosses this boundary. A crash here leaves a charged
        # release, even if the receiver has no matching record.
        if after_release:
            after_release()
        try:
            acknowledgement = self.receiver.send(key, submitted)
        except (StorageError, OSError, sqlite3.Error):
            acknowledgement = "unknown"
        if after_receive:
            after_receive()
        return self._finish(key, acknowledgement == "observed", "outcome")

    def reconcile(self, key: str) -> str:
        if type(key) is not str or key not in self._actions:
            raise ValueError("unknown action")
        with self._open(write=False) as (db, _):
            row = db.execute(
                "SELECT status FROM intents WHERE key=?", (key,)
            ).fetchone()
        if row is None or row[0] not in ("released", "unknown", "observed"):
            raise ValueError("no release to reconcile")
        return super().reconcile(key)

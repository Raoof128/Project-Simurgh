"""Ordering and recovery tests. The receiver is a different SQLite database."""

import json
import multiprocessing as mp
import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ledger import Ledger, StorageError
from receivers import Receiver

ACTIONS = {
    k: {
        "id": k,
        "operation": "send_report",
        "destination": "inbox",
        "body": "Report " + k,
    }
    for k in "AB"
}


def child(root, key, point, ready, resume, die):
    """The parent controls the interleaving. No clock-based ordering."""
    ledger = Ledger(root, ACTIONS, "atomic", 1)

    def barrier():
        if die:
            os._exit(79)
        ready.set()
        if not resume.wait(15):
            raise TimeoutError("parent did not release child")

    ledger.propose(ledger.handle(), ACTIONS[key], **{point: barrier})


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def new(self, policy="atomic", slots=1):
        return Ledger(self.root, ACTIONS, policy, slots)

    def test_only_atomic_keeps_slot_when_cancellation_follows_advisory_read(self):
        for policy in ("original", "narrow", "precheck", "atomic", "halt"):
            with self.subTest(policy=policy):
                ledger = Ledger(self.root / policy, ACTIONS, policy, 1)
                token = ledger.checkpoint(new_worker=True)
                ledger.propose(
                    token, ACTIONS["A"], before_admit=lambda: ledger.cancel("A")
                )
                ledger.propose(token, ACTIONS["B"])
                state = ledger.snapshot()
                self.assertEqual(state["effects"], ["B"] if policy == "atomic" else [])
                expected = {"halt": [], "atomic": ["B"]}.get(policy, ["A"])
                self.assertEqual(state["reserved"], expected)

    def test_refresh_current_and_previous_grant(self):
        ledger = self.new()
        old = ledger.handle()
        ledger.cancel("B")
        token = ledger.checkpoint(False)
        self.assertEqual(ledger.propose(old, ACTIONS["A"]), "blocked")
        self.assertEqual(ledger.current(), ["A"])
        self.assertEqual(ledger.propose(token, ACTIONS["B"]), "blocked")
        self.assertEqual(ledger.propose(token, ACTIONS["A"]), "observed")
        self.assertEqual(ledger.snapshot()["reserved"], ["A"])

    def test_stale_token_cannot_be_restored_after_two_switches(self):
        ledger = self.new()
        old = ledger.checkpoint(True)
        ledger.checkpoint(True)
        self.assertEqual(self.new().propose(old, ACTIONS["A"]), "blocked")
        self.assertEqual(ledger.snapshot()["reserved"], [])

    def test_cross_task_token_and_wrong_configuration(self):
        ledger = self.new()
        other = Ledger(self.root / "another", ACTIONS, "atomic", 1)
        self.assertEqual(other.propose(ledger.handle(), ACTIONS["A"]), "blocked")
        with self.assertRaises(ValueError):
            self.new("original")
        with self.assertRaises(ValueError):
            self.new(slots=2)

    def test_parent_revocation_persists(self):
        ledger = self.new()
        ledger.revoke_parent()
        token = self.new().checkpoint(True)
        self.assertEqual(ledger.current(), [])
        self.assertEqual(ledger.propose(token, ACTIONS["A"]), "blocked")
        self.assertEqual(ledger.snapshot()["reserved"], [])

    def test_expiry_at_boundary(self):
        ledger = self.new()
        ledger.advance_to(ledger.snapshot()["state"]["expires"])
        self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["A"]), "blocked")
        with self.assertRaises(ValueError):
            ledger.advance_to(0)

    def test_no_replay_after_cancellation(self):
        ledger = self.new()
        token = ledger.handle()
        self.assertEqual(ledger.propose(token, ACTIONS["A"]), "observed")
        ledger.cancel("A")
        ledger.cancel("B")
        self.assertEqual(ledger.current(), [])
        self.assertEqual(ledger.propose(token, ACTIONS["A"]), "blocked")
        self.assertEqual(ledger.snapshot()["effects"], ["A"])

    def test_malformed_and_changed_inputs_cannot_reserve(self):
        ledger = self.new()
        token = ledger.handle()
        for bad in [
            None,
            [],
            {},
            {"id": []},
            dict(ACTIONS["A"], destination="other"),
            dict(ACTIONS["A"], tenant="other"),
            dict(ACTIONS["A"], body="changed"),
            dict(ACTIONS["A"], body="x" * 8193),
            dict(ACTIONS["A"], body="\ud800"),
        ]:
            self.assertEqual(ledger.propose(token, bad), "blocked")
        self.assertEqual(ledger.propose("ü", ACTIONS["A"]), "blocked")
        self.assertEqual(ledger.snapshot()["reserved"], [])
        self.assertEqual(ledger.propose(token, ACTIONS["A"]), "observed")

    def test_argument_mutation_during_proposal(self):
        ledger = self.new()
        action = dict(ACTIONS["A"])
        ledger.propose(
            ledger.handle(), action, before_admit=lambda: action.update(body="changed")
        )
        self.assertEqual(ledger.snapshot()["receipts"][0]["action"], ACTIONS["A"])

    def test_duplicate_survives_worker_switch(self):
        ledger = self.new()
        ledger.propose(ledger.handle(), ACTIONS["A"])
        self.assertEqual(
            ledger.propose(ledger.checkpoint(True), ACTIONS["A"]), "observed"
        )
        self.assertEqual(len(ledger.snapshot()["arrivals"]), 1)

    def test_receiver_collision(self):
        receiver = Receiver(self.root / "receiver.sqlite", create=True)
        self.assertEqual(receiver.send("A", ACTIONS["A"]), "observed")
        self.assertEqual(receiver.send("A", ACTIONS["A"]), "observed")
        self.assertEqual(
            receiver.send("A", dict(ACTIONS["A"], body="drift")), "conflict"
        )
        snapshot = receiver.snapshot()
        self.assertEqual(len(snapshot["arrivals"]), 3)
        self.assertEqual([x["action"] for x in snapshot["receipts"]], [ACTIONS["A"]])

    def test_excessive_denied_proposals(self):
        ledger = self.new()
        for _ in range(64):
            ledger.propose(ledger.handle(), {})
        self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["B"]), "blocked")
        self.assertEqual(ledger.snapshot()["effects"], [])

    def test_ledger_missing_no_new_reservation(self):
        ledger = self.new()
        token = ledger.handle()
        ledger.path.unlink()
        with self.assertRaises(StorageError):
            ledger.propose(token, ACTIONS["A"])
        self.assertFalse(ledger.path.exists())
        with self.assertRaises(StorageError):
            self.new()

    def test_corrupt_policy_never_takes_the_original_branch(self):
        ledger = self.new()
        token = ledger.handle()
        ledger.cancel("A")
        with closing(sqlite3.connect(ledger.path)) as db, db:
            state = json.loads(db.execute("SELECT payload FROM task").fetchone()[0])
            state["policy"] = "typo"
            db.execute(
                "UPDATE task SET payload=?",
                (json.dumps(state, sort_keys=True, separators=(",", ":")),),
            )
        with self.assertRaises(StorageError):
            ledger.propose(token, ACTIONS["A"])

    def test_conflicting_receipt_is_a_storage_error(self):
        ledger = self.new()
        ledger.propose(ledger.handle(), ACTIONS["A"])
        with closing(sqlite3.connect(ledger.receiver.path)) as db, db:
            db.execute("UPDATE effects SET payload='{}'")
        with self.assertRaises(StorageError):
            ledger.reconcile("A")

    def test_missing_receiver_cannot_be_recreated_on_reconciliation(self):
        ledger = self.new()
        ledger.receiver.path.unlink()
        self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["A"]), "unknown")
        with self.assertRaises(StorageError):
            ledger.reconcile("A")
        self.assertFalse(ledger.receiver.path.exists())

    def test_lock_timeout_stops_before_effect(self):
        ledger = self.new()
        token = ledger.handle()
        connect = sqlite3.connect

        def fast_timeout(*args, **kwargs):
            return connect(*args, **{**kwargs, "timeout": 0.02})

        with closing(connect(ledger.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            with patch("receivers.sqlite3.connect", side_effect=fast_timeout):
                with self.assertRaises(StorageError):
                    ledger.propose(token, ACTIONS["A"])
        self.assertEqual(ledger.snapshot()["reserved"], [])
        self.assertEqual(ledger.snapshot()["receipts"], [])

    def test_deterministic_snapshot_omits_host_capabilities(self):
        results = []
        for folder in ("first", "second"):
            ledger = Ledger(self.root / folder, ACTIONS, "atomic", 1)
            token = ledger.checkpoint(True)
            ledger.cancel("B")
            ledger.propose(token, ACTIONS["A"])
            results.append(ledger.snapshot())
            self.assertNotIn(token, json.dumps(results[-1]))
        self.assertEqual(results[0], results[1])

    def test_racing_duplicate_and_sibling_admissions(self):
        ctx = mp.get_context("spawn")
        for second in ("A", "B"):
            with self.subTest(second=second):
                self.root = Path(self.temp.name) / second
                ledger = self.new()
                resume = ctx.Event()
                ready = [ctx.Event(), ctx.Event()]
                children = [
                    ctx.Process(
                        target=child,
                        args=(self.root, k, "before_admit", event, resume, False),
                    )
                    for k, event in zip(("A", second), ready, strict=True)
                ]
                try:
                    for proc in children:
                        proc.start()
                    for event in ready:
                        self.assertTrue(event.wait(10))
                    resume.set()
                    for proc in children:
                        proc.join(10)
                        self.assertEqual(proc.exitcode, 0)
                    state = ledger.snapshot()
                    self.assertEqual(len(state["arrivals"]), 1)
                    self.assertEqual(state["reserved"], state["effects"])
                finally:
                    resume.set()
                    for proc in children:
                        if proc.is_alive():
                            proc.kill()
                            proc.join(5)
                        proc.close()

    def test_io_error_never_acknowledges_or_retries(self):
        ledger = self.new()
        with patch.object(
            Receiver, "send", side_effect=sqlite3.OperationalError("disk full")
        ):
            self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["A"]), "unknown")
        self.assertEqual(self.new().propose(ledger.handle(), ACTIONS["A"]), "unknown")
        self.assertEqual(ledger.snapshot()["reserved"], ["A"])
        self.assertEqual(ledger.snapshot()["arrivals"], [])

    def _process(self, point, parent=None):
        ctx = mp.get_context("spawn")
        ready, resume = ctx.Event(), ctx.Event()
        process = ctx.Process(
            target=child, args=(self.root, "A", point, ready, resume, parent is None)
        )
        process.start()
        try:
            if parent is not None:
                self.assertTrue(ready.wait(10), "child did not reach barrier")
                parent()
                resume.set()
            process.join(10)
            self.assertEqual(process.exitcode, 79 if parent is None else 0)
        finally:
            resume.set()
            if process.is_alive():
                process.kill()
                process.join(5)
            process.close()

    def test_other_process_cancels_before_admission(self):
        ledger = self.new()
        self._process("before_admit", lambda: ledger.cancel("A"))
        self.assertEqual(ledger.snapshot()["reserved"], [])
        self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["B"]), "observed")

    def test_cancel_commits_after_admission_before_release(self):
        ledger = self.new()
        self._process("after_admit", lambda: ledger.cancel("A"))
        self.assertEqual(ledger.snapshot()["reserved"], ["A"])
        self.assertEqual(ledger.snapshot()["effects"], [])

    def test_retirement_after_admission_stops_release(self):
        ledger = self.new()
        self._process("after_admit", lambda: ledger.checkpoint(True))
        self.assertEqual(ledger.snapshot()["reserved"], ["A"])
        self.assertEqual(ledger.snapshot()["effects"], [])

    def test_cancel_after_release_cannot_undo_delivery(self):
        ledger = self.new()
        self._process("after_release", lambda: ledger.cancel("A"))
        self.assertEqual(ledger.snapshot()["effects"], ["A"])

    def test_duplicate_during_release_and_sibling_last_slot(self):
        ledger = self.new()

        def compete():
            self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["A"]), "unknown")
            self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["B"]), "blocked")

        self._process("after_release", compete)
        self.assertEqual(ledger.snapshot()["effects"], ["A"])
        self.assertEqual(len(ledger.snapshot()["arrivals"]), 1)

    def test_exit_before_commit_rolls_back(self):
        ledger = self.new()
        self._process("before_commit")
        self.assertEqual(ledger.snapshot()["reserved"], [])
        self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["B"]), "observed")

    def test_exit_after_reservation_or_release_no_resend(self):
        for point in ("after_admit", "after_release"):
            with self.subTest(point=point):
                self.root = Path(self.temp.name) / point
                ledger = self.new()
                self._process(point)
                self.assertEqual(self.new().reconcile("A"), "unknown")
                self.assertEqual(
                    ledger.propose(ledger.handle(), ACTIONS["A"]), "unknown"
                )
                self.assertEqual(ledger.snapshot()["reserved"], ["A"])
                self.assertEqual(ledger.snapshot()["arrivals"], [])

    def test_exit_after_receive_reconciles_receipt(self):
        ledger = self.new()
        self._process("after_receive")
        self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["A"]), "unknown")
        self.assertEqual(self.new().reconcile("A"), "observed")
        self.assertEqual(ledger.propose(ledger.handle(), ACTIONS["A"]), "observed")
        self.assertEqual(ledger.snapshot()["effects"], ["A"])
        self.assertEqual(len(ledger.snapshot()["arrivals"]), 1)


if __name__ == "__main__":
    unittest.main()

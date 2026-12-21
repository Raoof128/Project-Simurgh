"""Lifecycle, transaction, and input-boundary probes outside the scored matrix."""

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from capacity import CapacityLedger, StorageError, transaction
from predecessor import contracts, ledger


class CapacityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "task"
        self.actions = contracts.actions("reports")
        self.host = CapacityLedger(self.root, self.actions, 1, create=True)
        self.token = self.host.handle()

    def reopen(self):
        return CapacityLedger(self.root, self.actions, 1)

    def send(self, key, **hooks):
        return self.host.propose(self.token, self.actions[key], **hooks)

    def test_cancel_twice_retains_one_tombstone_and_never_reopens_it(self):
        def cancel():
            self.host.cancel("A")
            self.reopen().cancel("A")

        self.assertEqual(self.send("A", after_admit=cancel), "blocked")
        self.assertEqual(self.send("A"), "blocked")
        self.assertEqual(self.send("B"), "observed")
        new = self.reopen()
        self.assertEqual(
            new.propose(new.checkpoint(True), self.actions["A"]), "blocked"
        )
        self.assertEqual(new.propose(new.handle(), self.actions["B"]), "observed")
        snap = new.snapshot()
        self.assertEqual(
            [r["status"] for r in snap["reservations"]], ["retired", "observed"]
        )
        self.assertEqual([e["kind"] for e in snap["events"]].count("retired"), 1)
        self.assertEqual(len(snap["arrivals"]), 1)
        self.assertEqual(snap["effects"], ["B"])
        self.assertEqual(snap["state"]["revision"], 1)
        self.assertNotIn(self.token, json.dumps(snap))
        self.assertNotIn(new.handle(), json.dumps(snap))
        with self.assertRaises(ValueError):
            new.reconcile("A")

    def test_cancel_rollback_includes_permission_event_and_capacity(self):
        # Force failure at the final event, after the conditional UPDATE.
        with transaction(self.host.path) as db:
            db.execute("""CREATE TRIGGER refuse_retirement BEFORE INSERT ON events
                WHEN NEW.payload LIKE '%"kind":"retired"%'
                BEGIN SELECT RAISE(ABORT, 'disk fault'); END""")
        with self.assertRaises(StorageError):
            self.send("A", after_admit=lambda: self.host.cancel("A"))
        snap = self.reopen().snapshot()
        self.assertEqual(snap["state"]["allowed"], ["A", "B"])
        self.assertEqual(snap["state"]["revision"], 0)
        self.assertEqual(snap["reservations"][0]["status"], "pending")
        self.assertEqual([x["kind"] for x in snap["events"]], ["created", "reserved"])
        self.assertEqual(snap["effects"], [])

    def test_no_receipt_is_not_proof_of_non_dispatch(self):
        with patch.object(self.host.receiver, "send", side_effect=OSError("offline")):
            self.assertEqual(self.send("A"), "unknown")
        self.host.cancel("A")
        self.assertEqual(self.reopen().reconcile("A"), "unknown")
        self.assertEqual(self.send("B"), "blocked")
        self.assertEqual(self.host.snapshot()["arrivals"], [])

    def test_lost_ack_does_not_refund_even_after_reconciliation(self):
        send = self.host.receiver.send

        def lost_ack(*args):
            send(*args)
            raise sqlite3.OperationalError("no ack")

        with patch.object(self.host.receiver, "send", side_effect=lost_ack):
            self.assertEqual(self.send("A"), "unknown")
        self.assertEqual(self.send("A"), "unknown")
        self.host.cancel("A")
        self.assertEqual(self.send("B"), "blocked")
        self.assertEqual(self.reopen().reconcile("A"), "observed")
        self.assertEqual(self.send("B"), "blocked")
        self.assertEqual(len(self.host.snapshot()["arrivals"]), 1)

    def test_released_or_observed_intent_cannot_be_relabelled_or_deleted(self):
        def check():
            for sql in ("UPDATE intents SET status='retired'", "DELETE FROM intents"):
                with self.assertRaises(StorageError), transaction(self.host.path) as db:
                    db.execute(sql)

        self.assertEqual(self.send("A", after_release=check), "observed")
        check()
        self.assertEqual(self.send("B"), "blocked")

    def test_worker_change_alone_cannot_refund(self):
        self.assertEqual(
            self.send("A", after_admit=lambda: self.host.checkpoint(True)), "blocked"
        )
        self.token = self.host.handle()
        self.assertEqual(self.send("B"), "blocked")
        self.assertEqual(self.host.snapshot()["reservations"][0]["status"], "blocked")

    def test_recovery_does_not_override_parent_revocation(self):
        def cancel_and_revoke():
            self.host.cancel("A")
            self.host.revoke_parent()

        self.assertEqual(self.send("A", after_admit=cancel_and_revoke), "blocked")
        self.token = self.host.checkpoint(True)
        self.assertEqual(self.send("B"), "blocked")
        self.assertEqual(self.host.snapshot()["effects"], [])

    def test_expiry_between_admission_and_release(self):
        self.assertEqual(
            self.send("A", after_admit=lambda: self.host.advance_to(100)), "blocked"
        )
        self.assertEqual(self.send("B"), "blocked")
        self.assertEqual(self.host.snapshot()["effects"], [])

    def test_malformed_altered_and_stale_proposals(self):
        for invalid in (
            None,
            [],
            {},
            {"id": []},
            dict(self.actions["A"], body="edited"),
            dict(self.actions["A"], destination="other"),
        ):
            self.assertEqual(self.host.propose(self.token, invalid), "blocked")
        for invalid in ("C", None, 1):
            with self.assertRaises(ValueError):
                self.host.cancel(invalid)
        fresh = self.host.checkpoint(False)
        self.assertEqual(self.send("A"), "blocked")
        self.assertEqual(self.host.snapshot()["reserved"], [])
        action = dict(self.actions["B"])
        self.host.propose(
            fresh, action, before_admit=lambda: action.update(body="edited")
        )
        self.assertEqual(
            self.host.snapshot()["receipts"][0]["action"], self.actions["B"]
        )

    def test_proposal_limit_is_independent_of_recovery(self):
        self.send("A", after_admit=lambda: self.host.cancel("A"))
        for _ in range(ledger.PROPOSAL_LIMIT - 1):
            self.assertEqual(self.send("A"), "blocked")
        self.assertEqual(self.send("B"), "blocked")
        self.assertEqual(self.host.snapshot()["events"][-1]["reason"], "proposal_limit")

    def test_configuration_mismatch_or_reinitialization(self):
        for value in (True, 0, 2, 3):
            with self.assertRaises(ValueError):
                CapacityLedger(self.root, self.actions, value)
        with self.assertRaises(ValueError):
            CapacityLedger(self.root, contracts.actions("job_tickets"), 1)
        with self.assertRaises(StorageError):
            CapacityLedger(self.root, self.actions, 1, create=True)
        with self.assertRaises(StorageError):
            CapacityLedger(self.root.parent / "missing", self.actions, 1)

    def test_lost_store_never_recreates_capacity(self):
        self.host.path.unlink()
        with self.assertRaises(StorageError):
            self.reopen()
        with self.assertRaises(StorageError):
            self.send("A")
        self.assertFalse(self.host.path.exists())

    def test_receiver_loss_holds_release(self):
        self.host.receiver.path.unlink()
        self.assertEqual(self.send("A"), "unknown")
        self.host.cancel("A")
        self.assertEqual(self.send("B"), "blocked")
        with self.assertRaises(StorageError):
            self.reopen()
        self.assertFalse(self.host.receiver.path.exists())

"""Storage invariants, including exact deadline boundaries without wall-clock sleeps."""

import json
import sqlite3
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fleet import proposal
from stores import Queue, Receiver, contracts, MAX_PROPOSALS, MAX_ATTEMPTS


class QueueTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "state.db"
        self.q = Queue(self.path, "local-test", create=True)
        self.tick = 1000
        self.q.clock = lambda: self.tick
        self.q.submit("t", "reports", "baseline", 1, "AB")

    def test_same_request_and_conflicting_identity(self):
        self.assertEqual(
            self.q.submit("t", "reports", "baseline", 1, "AB")["status"], "duplicate"
        )
        self.assertEqual(
            self.q.submit("t", "reports", "baseline", 1, "BA")["status"], "conflict"
        )
        self.assertEqual(
            self.q.submit("t", "job_tickets", "baseline", 1, "AB")["status"], "conflict"
        )
        self.assertEqual(len(self.q.inspect("t")["events"]), 2)

    def test_creation_is_atomic_on_second_insert_error(self):
        with self.q.connect() as db:
            db.execute("""CREATE TRIGGER storage_fault BEFORE INSERT ON jobs WHEN NEW.key='B'
            BEGIN SELECT RAISE(ABORT, 'disk fault'); END""")
        with self.assertRaises(sqlite3.Error):
            self.q.submit("another", "reports", "f1", 2, "AB")
        with self.assertRaises(ValueError):
            self.q.inspect("another")

    def test_parallel_claimants_do_not_overspend(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            claims = list(pool.map(lambda n: self.q.claim(f"w{n}", 500), range(16)))
        self.assertEqual(sum(x["status"] == "leased" for x in claims), 1)
        self.assertEqual(self.q.inspect("t")["charged"], 1)

    def test_expiry_at_boundary_and_old_attempt_rejection(self):
        first = proposal(self.q.claim("w", 500))
        self.tick = 1500
        self.assertEqual(self.q.release("w", **first)["status"], "stale")
        second = proposal(self.q.claim("w", 500))
        self.assertEqual(second["attempt"], 2)
        self.assertNotEqual(first["lease"], second["lease"])
        self.assertEqual(self.q.release("w", **first)["status"], "stale")
        self.assertEqual(self.q.release("w", **second)["status"], "released")

    def test_exhausted_attempts_stay_charged_until_cancel(self):
        for _ in range(MAX_ATTEMPTS):
            self.assertEqual(self.q.claim("w", 500)["key"], "A")
            self.tick += 500
        self.assertEqual(self.q.claim("w", 500), {"status": "idle"})
        self.assertEqual(self.q.inspect("t")["jobs"][0]["state"], "exhausted")
        self.assertEqual(self.q.inspect("t")["charged"], 1)
        self.q.cancel("t", "A")
        self.assertEqual(self.q.claim("w", 500)["key"], "B")

    def test_changed_renderer_cannot_replace_authorization(self):
        job = self.q.claim("w", 500)
        original = proposal(job)
        other = contracts.actions("reports", "f2")
        with patch.object(contracts, "actions", return_value=other):
            self.assertEqual(
                self.q.submit("t", "reports", "baseline", 1, "AB")["status"], "conflict"
            )
            self.assertEqual(self.q.release("w", **proposal(job))["status"], "rejected")
            self.assertEqual(self.q.release("w", **original)["status"], "released")
            self.assertEqual(self.q.lookup("t", "A"), original["action"])

    def test_failed_proposals_do_not_reset_the_limit(self):
        approved = proposal(self.q.claim("w", 500))
        for _ in range(MAX_PROPOSALS):
            invalid = dict(approved, action={})
            self.assertEqual(self.q.release("w", **invalid)["status"], "rejected")
        self.assertEqual(self.q.release("w", **approved)["status"], "limited")
        self.assertEqual(self.q.inspect("t")["charged"], 1)

    def test_stale_lease_cannot_cross_worker_task_or_action(self):
        self.q.submit("other", "reports", "baseline", 1, "AB")
        claim = self.q.claim("w", 500)
        p = proposal(claim)
        self.q.claim("w", 500)
        for change in (
            {"lease": "wrong"},
            {"attempt": True},
            {"task": "other"},
            {"key": "B"},
        ):
            self.assertEqual(self.q.release("w", **{**p, **change})["status"], "stale")
        self.assertEqual(self.q.release("wrong", **p)["status"], "stale")
        self.assertNotIn(p["lease"], json.dumps(self.q.inspect("t")))

    def test_reconnect_does_not_revive_retired_job(self):
        claim = proposal(self.q.claim("w", 500))
        self.q.cancel("t", "A")
        reopened = Queue(self.path, "local-test")
        self.assertEqual(reopened.release("w", **claim)["status"], "stale")
        self.assertEqual(reopened.claim("w", 500)["key"], "B")
        with self.assertRaises(ValueError):
            reopened.lookup("t", "A")

    def test_late_failure_does_not_downgrade_positive_receipt(self):
        self.q.release("w", **proposal(self.q.claim("w", 500)))
        self.q.finish("t", "A", True)
        self.assertEqual(self.q.finish("t", "A", False)["status"], "observed")
        self.assertEqual(self.q.claim("w", 500)["status"], "idle")

    def test_receiver_rejects_rebinding_and_counts_replays(self):
        sink = Receiver(self.path.parent / "sink", "local-test", create=True)
        a = contracts.actions("reports")["A"]
        sink.accept("t", "A", a)
        sink.accept("t", "A", a)
        saved = sink.accept("t", "A", dict(a, body="changed"))
        self.assertEqual(saved["action"], a)
        self.assertEqual(
            [x["status"] for x in sink.inspect("t")["arrivals"]],
            ["inserted", "duplicate", "conflict"],
        )
        self.assertIsNone(sink.receipt("elsewhere", "A")["action"])

    def test_missing_swapped_or_recreated_store_stops(self):
        with self.assertRaises(FileExistsError):
            Queue(self.path, "local-test", create=True)
        with self.assertRaises(ValueError):
            Queue(self.path, "other")
        with self.assertRaises(ValueError):
            Receiver(self.path, "local-test")
        self.path.unlink()
        with self.assertRaises(OSError):
            self.q.claim("w", 500)
        self.assertFalse(self.path.exists())

    def test_malformed_specific_inputs(self):
        for task in ("", "x" * 65, "invalid name", 0):
            with self.assertRaises(ValueError):
                self.q.submit(task, "reports", "baseline", 1, "AB")
        for slots in (0, 3, True):
            with self.assertRaises(ValueError):
                self.q.submit("r", "reports", "baseline", slots, "AB")
        with self.assertRaises(ValueError):
            self.q.cancel("t", "C")
        with self.assertRaises(ValueError):
            self.q.submit("r", "no", "baseline", 1, "AB")

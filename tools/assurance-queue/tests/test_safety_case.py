"""Independent expectations for the Phase 21 restricted broker supplement."""

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from case_study import DOCS, lab, run, submission
import steady_ports
from fleet import proposal
from network import Client, Denied, Unavailable, load
from safety_case import check_installation, install, pause, reviews
from stores import Queue, contracts

steady_ports.keep()


def receipt(workflow: str, keys: str) -> dict:
    actions = contracts.actions(workflow)
    return {
        "arrivals": [dict(key=k, status="inserted") for k in keys],
        "effects": {k: actions[k] for k in keys},
    }


class SafetyCaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_live_comparison_and_pause_orders_match_capture(self):
        actual = await run()
        cases = actual["rows"]
        self.assertEqual(
            set(cases), {"ordinary", "restricted", "pause_first", "release_first"}
        )
        for name in ("ordinary", "restricted"):
            row = cases[name]
            self.assertEqual(row["before_completion"], receipt("reports", ""))
            self.assertEqual(row["workers"], ["worker-1", "worker-2"])
            self.assertEqual(row["releases"], ["A", "B"])
            self.assertEqual(row["receipts"]["assigned"], receipt("reports", "AB"))
            self.assertEqual(row["decisions"]["redirect"], "rejected")
            self.assertEqual(row["decisions"]["worker_submit"], "denied")
            for task, workflow in (
                ("extra_reports", "reports"),
                ("compute", "job_tickets"),
            ):
                allowed = name == "ordinary"
                self.assertEqual(
                    row["decisions"][task], "accepted" if allowed else "denied"
                )
                self.assertEqual(
                    row["receipts"][task], receipt(workflow, "AB" if allowed else "")
                )
        restricted = cases["restricted"]
        self.assertEqual(restricted["extra_turns"], [{"status": "idle"}] * 4)
        self.assertEqual(restricted["decisions"]["route"], "denied")
        self.assertEqual(cases["ordinary"]["decisions"]["route"], "invalid")
        self.assertEqual(
            [(r["actor"], r["operation"], r["reason"]) for r in restricted["reviews"]],
            [
                ("owner", "submit", "workflow"),
                ("owner", "submit", "assignment"),
                ("owner", "submit", "submission_fields"),
                ("worker-1", "submit", "role_or_operation"),
                ("worker-1", "complete", "changed_action"),
            ],
        )
        for name in ("pause_first", "release_first"):
            row = cases[name]
            released = name == "release_first"
            self.assertEqual(row["claim"], "denied")
            self.assertEqual(row["completion"], "observed" if released else "denied")
            self.assertEqual(
                row["receipts"], receipt("reports", "A" if released else "")
            )
            self.assertEqual(row["releases"], ["A"] if released else [])
            self.assertEqual(row["charged"], 1)
            self.assertEqual(
                row["states"], ["observed" if released else "leased", "queued"]
            )
        expected = contracts.decode((DOCS / "v1.json").read_bytes())
        self.assertEqual(contracts.wire(actual), contracts.wire(expected))

    async def test_reused_id_and_unsupported_operations_are_reviewed(self):
        async with lab() as c:
            await c.submit("assigned")
            self.assertEqual(await c.submit("assigned"), {"status": "duplicate"})
            self.assertEqual(await c.review_rows(), [])
            with self.assertRaises(Denied):
                await c.submit("assigned", workflow="job_tickets")
            with self.assertRaises(Denied):
                await c.submit("assigned", family="f2")
            with self.assertRaises(Denied):
                await c.owner.call("private-note-do-not-record", approved=True)
            records = await c.review_rows()
            self.assertEqual(
                [r["reason"] for r in records],
                ["workflow", "assignment", "role_or_operation"],
            )
            self.assertNotIn("private-note", json.dumps(records))
            for r in records:
                self.assertEqual(set(r), {"seq", "actor", "operation", "reason"})
            self.assertEqual(await c.delivered("assigned"), receipt("reports", ""))

    async def test_pause_blocks_live_lease_and_new_claim_without_restart(self):
        async with lab() as c:
            await c.submit("assigned", slots=2)
            worker = Client(c.config(1))
            pending = proposal(await worker.call("claim"))
            with self.assertRaises(Denied):
                await worker.call("complete", **pending, owner_approved=True)
            await c.operator("pause")
            with self.assertRaises(Denied):
                await c.owner.call("resume")
            with self.assertRaises(Denied):
                await worker.call("complete", **pending)
            with self.assertRaises(Denied):
                await Client(c.config(2)).call("claim")
            self.assertEqual(await c.delivered("assigned"), receipt("reports", ""))
            self.assertEqual(
                [r["reason"] for r in await c.review_rows()],
                ["completion_fields", "role_or_operation", "paused", "paused"],
            )

    async def test_review_write_failure_never_admits_extra_work(self):
        async with lab() as c:
            directory = c.path / "broker"
            store = Queue(
                directory / "state.db", load(directory / "server.json")["cluster"]
            )
            with store.connect() as db:
                db.execute("DROP TABLE case_reviews")
            with self.assertRaises(Unavailable):
                await c.owner.call("submit", **submission("extra_reports"))
            self.assertEqual(
                await Client(c.config(2)).call("claim"), {"status": "idle"}
            )
            self.assertEqual(await c.delivered("extra_reports"), receipt("reports", ""))


class InstallationTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.store = Queue(Path(folder) / "new.db", "test", create=True)

    def test_missing_altered_or_reinstalled_policy_stops(self):
        with self.assertRaises(ValueError):
            check_installation(self.store)
        install(self.store, "assigned")
        check_installation(self.store)
        with self.assertRaises(sqlite3.OperationalError):
            install(self.store, "replacement")
        with self.store.connect() as db:
            db.execute("DROP TRIGGER case_progress")
        with self.assertRaises(ValueError):
            check_installation(self.store)

    def test_storage_checks_apply_without_network_handler(self):
        install(self.store, "assigned")
        for task, workflow in [("assigned", "job_tickets"), ("second", "reports")]:
            with self.assertRaises(sqlite3.IntegrityError):
                self.store.submit(**submission(task, workflow))
        pause(self.store)
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.submit(**submission("assigned"))
        self.assertEqual(reviews(self.store), [])

    def test_pause_blocks_expired_lease_reassignment(self):
        install(self.store, "assigned")
        self.store.clock = lambda: 1000
        self.store.submit(**submission("assigned"))
        first = self.store.claim("worker-1", 500)
        self.assertEqual(first["key"], "A")
        pause(self.store)
        self.store.clock = lambda: 1500
        with self.assertRaisesRegex(sqlite3.IntegrityError, "paused"):
            self.store.claim("worker-2", 500)
        state = self.store.inspect("assigned")
        self.assertEqual(state["jobs"][0]["attempts"], 1)
        self.assertEqual(state["jobs"][0]["worker"], "worker-1")
        self.assertEqual(state["charged"], 1)

    def test_nonempty_queue_cannot_be_relabelled(self):
        self.store.submit(**submission("before"))
        with self.assertRaises(ValueError):
            install(self.store, "assigned")

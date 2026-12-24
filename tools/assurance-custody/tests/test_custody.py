"""The receiver's own approval, the monitor's record and what happens between them."""

import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from custody import Custodian, Monitor, contracts, digest  # noqa: E402

ACTIONS = contracts.actions("reports", "baseline")
A, B = ACTIONS["A"], ACTIONS["B"]
CHANGED = dict(A, destination="external")


class Base(unittest.TestCase):
    policy = "approval"

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = Path(scratch.name) / "state.db"
        self.clock = 1_000_000
        self.receiver = self.open(create=True)

    def open(self, create=False, policy=None):
        r = Custodian(
            self.path, "c", policy or self.policy, lease_ms=3000, create=create
        )
        r.clock = lambda: self.clock
        return r

    def log(self, kind):
        return self.receiver.log(kind)["rows"]

    def effects(self, task="t"):
        return self.receiver.inspect(task)["effects"]

    def arrivals(self, task="t"):
        return [
            (a["key"], a["status"]) for a in self.receiver.inspect(task)["arrivals"]
        ]

    def reasons(self):
        return [r["reason"] for r in self.log("refusals")]


class ApprovalTests(Base):
    def test_an_approved_item_is_delivered_once(self):
        self.receiver.approve("t", "A", digest(A))
        want = dict(task="t", key="A", action=A)
        self.assertEqual(self.receiver.accept("t", "A", A), want)
        self.assertEqual(self.receiver.accept("t", "A", A), want)
        self.assertEqual(self.effects(), {"A": A})
        self.assertEqual(self.arrivals(), [("A", "inserted"), ("A", "duplicate")])
        self.assertEqual(self.receiver.receipt("t", "A"), want)

    def test_an_item_nobody_approved_is_refused_and_recorded_without_its_text(self):
        self.assertIsNone(self.receiver.accept("t", "A", A))
        self.assertEqual((self.effects(), self.arrivals()), ({}, []))
        (row,) = self.log("refusals")
        self.assertEqual(
            row, dict(task="t", key="A", digest=digest(A), reason="unapproved")
        )

    def test_a_changed_payload_is_refused_and_cannot_take_the_approved_place(self):
        self.receiver.approve("t", "A", digest(A))
        self.assertIsNone(self.receiver.accept("t", "A", CHANGED))
        self.assertEqual(self.reasons(), ["payload"])
        self.receiver.accept("t", "A", A)
        self.assertEqual(self.effects(), {"A": A})
        self.assertIsNone(self.receiver.accept("t", "A", CHANGED))
        self.assertEqual(self.effects(), {"A": A})

    def test_an_approval_covers_one_task_and_one_key(self):
        self.receiver.approve("t", "A", digest(A))
        self.assertIsNone(self.receiver.accept("u", "A", A))
        self.assertIsNone(self.receiver.accept("t", "B", B))
        self.assertEqual(self.reasons(), ["unapproved", "unapproved"])

    def test_an_approval_cannot_be_changed_or_restored(self):
        self.assertEqual(
            self.receiver.approve("t", "A", digest(A)), {"status": "approved"}
        )
        self.assertEqual(
            self.receiver.approve("t", "A", digest(A)), {"status": "approved"}
        )
        self.assertEqual(
            self.receiver.approve("t", "A", digest(CHANGED)), {"status": "conflict"}
        )
        self.assertEqual(self.receiver.withdraw("t", "A"), {"status": "withdrawn"})
        self.assertEqual(
            self.receiver.approve("t", "A", digest(A)), {"status": "conflict"}
        )
        self.assertIsNone(self.receiver.accept("t", "A", A))
        self.assertEqual(self.reasons(), ["withdrawn"])

    def test_a_withdrawal_after_delivery_is_too_late(self):
        self.assertEqual(self.receiver.withdraw("t", "A"), {"status": "missing"})
        self.receiver.approve("t", "A", digest(A))
        self.receiver.accept("t", "A", A)
        self.assertEqual(self.receiver.withdraw("t", "A"), {"status": "too_late"})
        self.assertEqual(self.effects(), {"A": A})

    def test_malformed_fields_change_nothing(self):
        bad = ["", "A" * 64, "0" * 63, "0" * 65, None, 7, "0" * 64 + "\n"]
        for value in bad:
            for call in (self.receiver.approve, self.receiver.record):
                with self.subTest(value=value, call=call.__name__):
                    with self.assertRaises((ValueError, TypeError)):
                        call("t", "A", value)
        for task, key in (("", "A"), ("t", "C"), ("../t", "A"), (None, "A")):
            for call in (self.receiver.approve, self.receiver.record):
                with self.assertRaises(ValueError):
                    call(task, key, digest(A))
            with self.assertRaises(ValueError):
                self.receiver.withdraw(task, key)
            with self.assertRaises(ValueError):
                self.receiver.accept(task, key, A)
        for action in (None, [], {}, dict(A, id="B")):
            with self.assertRaises(ValueError):
                self.receiver.accept("t", "A", action)
        self.assertEqual(set(self.receiver.custody()["totals"].values()), {0})

    def test_logs_come_in_pages_and_the_totals_stay_readable(self):
        for n in range(230):
            self.receiver.accept(f"x-{n}", "A", A)
        self.assertEqual(self.receiver.custody()["totals"]["refusals"], 230)
        seen, after = [], 0
        while after is not None:
            page = self.receiver.log("refusals", after)
            self.assertLessEqual(len(page["rows"]), 100)
            seen += page["rows"]
            after = page["next"]
        self.assertEqual([r["task"] for r in seen], [f"x-{n}" for n in range(230)])

    def test_a_task_history_shows_its_first_arrivals_and_the_total(self):
        self.receiver.approve("t", "A", digest(A))
        for _ in range(130):
            self.receiver.accept("t", "A", A)
        page = self.receiver.inspect("t")
        self.assertEqual((len(page["arrivals"]), page["arrivals_total"]), (100, 130))
        self.assertEqual(page["arrivals"][0]["status"], "inserted")
        self.assertEqual(page["effects"], {"A": A})

    def test_every_arrival_and_effect_can_be_read_page_by_page(self):
        self.receiver.approve("t", "A", digest(A))
        for _ in range(130):
            self.receiver.accept("t", "A", A)
        rows, after = [], 0
        while after is not None:
            page = self.receiver.log("arrivals", after)
            rows, after = rows + page["rows"], page["next"]
        self.assertEqual(
            [r["status"] for r in rows], ["inserted"] + ["duplicate"] * 129
        )
        self.assertEqual(
            self.log("effects"), [dict(task="t", key="A", digest=digest(A))]
        )
        totals = self.receiver.custody()["totals"]
        self.assertEqual((totals["arrivals"], totals["effects"]), (130, 1))

    def test_an_oversized_item_is_refused_and_recorded_even_if_approved(self):
        for task, size in (("fits", 3900), ("over", 4096)):
            big = dict(A, extra="x" * size)
            self.receiver.approve(task, "A", digest(big))
            self.receiver.accept(task, "A", big)
        self.assertEqual([r["task"] for r in self.log("effects")], ["fits"])
        self.assertEqual(self.reasons(), ["oversized"])

    def test_a_log_request_is_checked(self):
        for kind in ("", "heartbeat", "approvals; DROP TABLE held", None, ["held"]):
            with self.assertRaises(ValueError):
                self.receiver.log(kind)
        for after in (-1, True, "0", 1.0, None):
            with self.assertRaises(ValueError):
                self.receiver.log("held", after)

    def test_a_lost_or_foreign_store_stops_the_service(self):
        self.receiver.approve("t", "A", digest(A))
        with self.assertRaises(ValueError):
            Custodian(self.path, "other", "approval", lease_ms=3000)
        self.path.unlink()
        for call in (
            lambda: self.receiver.accept("t", "A", A),
            self.receiver.custody,
            self.open,
        ):
            with self.assertRaises(OSError):
                call()
        self.assertFalse(self.path.exists())

    def test_an_unknown_policy_is_an_error(self):
        for name in ("", "none", "RECORD", None):
            with self.assertRaises(ValueError):
                Custodian(self.path, "c", name, lease_ms=3000)


class RecordTests(Base):
    policy = "record"

    def setUp(self):
        super().setUp()
        for key, action in ACTIONS.items():
            self.receiver.approve("t", key, digest(action))

    def held(self):
        return [(h["task"], h["key"]) for h in self.log("held")]

    def test_an_item_with_a_record_is_delivered(self):
        self.receiver.record("t", "A", digest(A))
        self.receiver.accept("t", "A", A)
        self.assertEqual((self.effects(), self.held()), ({"A": A}, []))

    def test_an_item_without_a_record_is_held_and_reported_as_absent(self):
        self.assertEqual(
            self.receiver.accept("t", "A", A), dict(task="t", key="A", action=None)
        )
        self.assertEqual((self.effects(), self.held()), ({}, [("t", "A")]))
        self.assertIsNone(self.receiver.receipt("t", "A")["action"])
        self.assertEqual(self.reasons(), [])

    def test_a_later_record_delivers_a_held_item_once_with_one_arrival(self):
        self.receiver.accept("t", "A", A)
        self.assertEqual(
            self.receiver.record("t", "A", digest(A)),
            {"status": "recorded", "delivered": True},
        )
        self.assertEqual(
            self.receiver.record("t", "A", digest(A)),
            {"status": "recorded", "delivered": False},
        )
        self.assertEqual((self.effects(), self.held()), ({"A": A}, []))
        self.assertEqual(self.arrivals(), [("A", "held")])
        self.assertEqual(self.receiver.receipt("t", "A")["action"], A)

    def test_records_for_other_items_do_not_help(self):
        self.receiver.accept("t", "A", A)
        self.receiver.record("u", "A", digest(A))
        self.receiver.record("t", "B", digest(A))
        self.receiver.record("t", "A", digest(CHANGED))
        self.assertEqual((self.effects(), self.held()), ({}, [("t", "A")]))

    def test_an_earlier_record_for_another_task_does_not_help(self):
        self.receiver.record("u", "A", digest(A))
        self.receiver.record("t", "B", digest(A))
        self.receiver.accept("t", "A", A)
        self.assertEqual((self.effects(), self.held()), ({}, [("t", "A")]))

    def test_a_record_does_not_approve(self):
        self.receiver.record("u", "A", digest(A))
        self.assertIsNone(self.receiver.accept("u", "A", A))
        self.assertEqual(self.reasons(), ["unapproved"])

    def test_a_withdrawn_item_is_not_delivered_by_a_later_record(self):
        self.receiver.accept("t", "A", A)
        self.receiver.withdraw("t", "A")
        self.assertEqual(
            self.receiver.record("t", "A", digest(A)),
            {"status": "recorded", "delivered": False},
        )
        self.assertEqual(self.effects(), {})

    def test_a_second_arrival_of_a_held_item_stays_held(self):
        for _ in range(2):
            self.assertIsNone(self.receiver.accept("t", "A", A)["action"])
        self.assertEqual(self.held(), [("t", "A")])
        self.receiver.record("t", "A", digest(A))
        self.assertEqual(self.receiver.accept("t", "A", A)["action"], A)
        self.assertEqual(
            self.arrivals(), [("A", "held"), ("A", "held"), ("A", "duplicate")]
        )

    def test_held_items_survive_a_restart(self):
        self.receiver.accept("t", "A", A)
        self.receiver = self.open()
        self.assertEqual(self.held(), [("t", "A")])
        self.receiver.record("t", "A", digest(A))
        self.assertEqual(self.effects(), {"A": A})

    def test_a_beating_monitor_is_not_a_record(self):
        self.receiver.beat()
        self.receiver.accept("t", "A", A)
        self.assertEqual(self.held(), [("t", "A")])

    def test_an_arrival_and_its_record_together_always_deliver_once(self):
        for n in range(60):
            task = f"race-{n}"
            self.receiver.approve(task, "A", digest(A))
            gate = threading.Barrier(2)
            errors = []

            def go(call, *args):
                try:
                    gate.wait(5)
                    call(*args)
                except Exception as exc:
                    errors.append(exc)

            pair = [
                threading.Thread(target=go, args=(self.receiver.accept, task, "A", A)),
                threading.Thread(
                    target=go, args=(self.receiver.record, task, "A", digest(A))
                ),
            ]
            for t in pair:
                t.start()
            for t in pair:
                t.join(10)
            self.assertEqual(errors, [])
            self.assertEqual(self.effects(task), {"A": A})
            self.assertEqual(len(self.arrivals(task)), 1)
        self.assertEqual(self.held(), [])


class LeaseTests(Base):
    policy = "lease"

    def setUp(self):
        super().setUp()
        for key, action in ACTIONS.items():
            self.receiver.approve("t", key, digest(action))

    def test_no_heartbeat_yet_means_held(self):
        self.receiver.accept("t", "A", A)
        self.assertFalse(self.receiver.custody()["lease_live"])
        self.assertEqual(self.effects(), {})

    def test_the_lease_ends_at_its_period(self):
        self.receiver.beat()
        self.clock += 2999
        self.assertTrue(self.receiver.custody()["lease_live"])
        self.receiver.accept("t", "A", A)
        self.clock += 1
        self.assertFalse(self.receiver.custody()["lease_live"])
        self.receiver.accept("t", "B", B)
        self.assertEqual(self.effects(), {"A": A})

    def test_a_clock_that_goes_back_ends_the_lease(self):
        self.receiver.beat()
        self.clock -= 1
        self.assertFalse(self.receiver.custody()["lease_live"])

    def test_neither_a_record_nor_a_later_heartbeat_releases_a_held_item(self):
        self.receiver.accept("t", "A", A)
        self.receiver.record("t", "A", digest(A))
        self.receiver.beat()
        self.assertEqual(self.effects(), {})
        self.assertEqual(self.receiver.custody()["totals"]["held"], 1)


class MonitorTests(unittest.TestCase):
    def test_it_keeps_each_exact_payload_it_was_shown_once(self):
        with tempfile.TemporaryDirectory() as scratch:
            m = Monitor(Path(scratch) / "state.db", "c", create=True)
            for action in (A, A, CHANGED):
                m.show("t", "A", action)
            self.assertEqual(
                m.shown(),
                [dict(task="t", key="A", digest=digest(x)) for x in (A, CHANGED)],
            )
            with self.assertRaises(ValueError):
                m.show("t", "A", B)


if __name__ == "__main__":
    unittest.main()

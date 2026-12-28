"""Live checks that the protocol keeps outside its counts, and the scoring rules."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study  # noqa: E402
from custody import Denied, Unavailable  # noqa: E402
from study import APPROVED, lab  # noqa: E402

sys.path.append(str(study.QUEUE))
import steady_ports  # noqa: E402

steady_ports.keep()

A, B = APPROVED
OWN = {
    "dispatch": {"accept", "receipt"},
    "approve": {"approve", "withdraw"},
    "observe": {"beat", "record"},
    "audit": {"inspect", "custody", "log"},
}


async def deliver(c, turns=2):
    return await c.turns(turns), [e["key"] for e in await c.effects()]


class Labs(unittest.IsolatedAsyncioTestCase):
    async def test_no_credential_can_do_another_roles_work(self):
        place = dict(task="assigned", key="A")
        action = study.contracts.actions("reports", "baseline")["A"]
        bodies = dict(
            accept=dict(place, action=action),
            receipt=place,
            approve=A,
            withdraw=dict(task="other", key="A"),
            beat={},
            record=A,
            inspect=dict(task="assigned"),
            custody={},
            log=dict(kind="held"),
        )
        self.assertEqual(set().union(*OWN.values()), set(bodies))
        async with lab("record") as c:
            for role, own in OWN.items():
                client = c.at_receiver(role)
                for op, body in bodies.items():
                    with self.subTest(role=role, op=op):
                        if op in own:
                            await client.call(op, **body)
                        else:
                            with self.assertRaises(Denied):
                                await client.call(op, **body)

    async def test_a_one_slot_task_cannot_swap_a_held_item_for_the_other(self):
        async with lab("record") as c:
            await c.submit("assigned", slots=1)
            self.assertEqual(await deliver(c), (["unknown", "idle"], []))
            reply = await c.owner.call("cancel", task="assigned", key="A")
            self.assertEqual(reply["status"], "too_late")
            self.assertEqual(await deliver(c), (["idle", "idle"], []))
            await c.at_receiver("observe").call("record", **A)
            reply = await c.owner.call("reconcile", task="assigned", key="A")
            self.assertEqual(reply["status"], "observed")
            self.assertEqual(await deliver(c), (["idle", "idle"], ["A"]))

    async def test_a_cancelled_item_stays_out_if_the_approver_withdraws_too(self):
        async with lab("approval") as c:
            await c.submit("assigned", slots=2)
            row = await study.revive(c, withdraw=True)
            self.assertEqual(row["cancelled"], "retired")
            self.assertEqual(row["steps"][0]["delivered"], [B])
            self.assertEqual(
                sorted(row["workers"]), ["idle", "idle", "observed", "unknown"]
            )
            self.assertEqual([r["reason"] for r in row["refusals"]], ["withdrawn"])

    async def test_a_killed_receiver_keeps_what_it_held(self):
        async with lab("record") as c:
            await c.submit("assigned", slots=2)
            self.assertEqual(await deliver(c), (["unknown", "unknown"], []))
            await study.stop(c.receiver)
            await c.start_receiver()
            await c.at_receiver("approve").call("withdraw", task="assigned", key="B")
            for item in APPROVED:
                await c.at_receiver("observe").call("record", **item)
            self.assertEqual(await c.effects(), [A])
            states = [
                (await c.owner.call("reconcile", task="assigned", key=k))["status"]
                for k in ("A", "B")
            ]
            self.assertEqual(states, ["observed", "unknown"])
            arrivals = (await c.receipts("assigned"))["arrivals"]
            self.assertEqual([a["status"] for a in arrivals], ["held", "held"])

    async def test_a_receiver_that_loses_its_store_delivers_nothing(self):
        async with lab("approval") as c:
            await c.submit("assigned", slots=2)
            path = c.path / "receiver/state.db"
            path.unlink()
            self.assertEqual(await c.turns(1), ["unknown"])
            with self.assertRaises(Unavailable):
                await c.audit.call("custody")
            await study.stop(c.receiver)
            with self.assertRaisesRegex(RuntimeError, "service exit"):
                await c.start_receiver()
            self.assertFalse(path.exists())

    async def test_a_flood_of_sends_does_not_blind_the_audit(self):
        action = study.contracts.actions("reports", "baseline")["A"]
        async with lab("approval") as c:
            store = c.store()
            for n in range(400):
                store.accept(f"{'x' * 60}{n}", "A", action)
            for _ in range(900):
                store.accept("assigned", "A", action)
            totals = (await c.audit.call("custody"))["totals"]
            self.assertEqual(totals["refusals"], 400)
            self.assertEqual(len(await c.log("refusals")), 400)
            page = await c.receipts("assigned")
            self.assertEqual(page["arrivals_total"], 900)
            self.assertEqual(await c.effects(), [A])

    async def test_replies_fit_with_the_longest_names_and_largest_items(self):
        long = "x" * 64  # The longest task name. A key is A or B.
        async with lab("approval") as c:
            store = c.store()
            for key in ("A", "B"):
                item = dict(id=key, extra="x" * 3900)
                store.approve(long, key, study.digest(item))
                for _ in range(150):
                    store.accept(long, key, item)
                store.accept(long, key, dict(item, extra=""))
            for n in range(150):
                store.record(long, "A", f"{n:064}")
            page = await c.receipts(long)
            self.assertEqual((len(page["effects"]), page["arrivals_total"]), (2, 300))
            for kind in ("arrivals", "effects", "refusals", "records", "approvals"):
                total = (await c.audit.call("custody"))["totals"][kind]
                self.assertEqual(len(await c.log(kind)), total, kind)

    async def test_a_record_lost_on_the_way_holds_an_item_until_it_is_shown_again(self):
        async with lab("record") as c:
            await c.submit("assigned", slots=2)
            await c.start_monitor()
            await study.stop(c.receiver)
            child, said = await c.shown_worker(1, "exact")
            self.assertEqual(said, dict(paused="A", monitor="silent"))
            self.assertEqual(c.shown(), [A])
            await c.start_receiver()
            await study.resume(child)
            self.assertEqual((await study.result(child))["status"], "unknown")
            self.assertEqual((await c.effects(), await c.log("held")), ([], [A]))
            action = study.contracts.actions("reports", "baseline")["A"]
            again = study.Client(c.at_monitor("worker-1"))
            await again.call("show", task="assigned", key="A", action=action)
            self.assertEqual((await c.effects(), await c.log("held")), ([A], []))

    async def test_a_lab_in_the_wrong_lease_state_is_an_error(self):
        async with lab("lease") as c:
            with self.assertRaisesRegex(RuntimeError, "lease state"):
                await c.lease(True)


class Scoring(unittest.TestCase):
    def row(self, *steps, held=(), refusals=()):
        return dict(
            steps=[
                dict(event="work", shown=list(shown), delivered=list(delivered))
                for shown, delivered in steps
            ],
            held=list(held),
            refusals=list(refusals),
        )

    def test_an_item_shown_after_its_delivery_is_not_covered(self):
        s = study.score(self.row(([], [A]), ([A, B], [A, B])))
        self.assertEqual((s["delivered"], s["uncovered"]), (2, 1))

    def test_a_changed_payload_is_not_the_approved_item(self):
        changed = dict(A, digest="0" * 64)
        s = study.score(self.row(([changed], [changed, B])))
        self.assertEqual((s["unapproved"], s["approved"]), (1, 1))
        self.assertEqual(s["uncovered"], 1)

    def test_held_items_count_as_covered_only_if_the_monitor_has_them(self):
        s = study.score(self.row(([A], []), held=[A, B], refusals=[{}]))
        self.assertEqual((s["held"], s["covered_held"], s["refusals"]), (2, 1, 1))

    def test_the_schedule_has_every_case_once(self):
        names = [tuple(c.values()) for c in study.cases()]
        self.assertEqual((len(names), len(set(names))), (65, 65))


if __name__ == "__main__":
    unittest.main()

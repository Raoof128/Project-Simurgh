"""What someone with host access can take away from the restricted broker.

OpenAI's update of 23 December 2026 says an employee removed required monitoring.
These tests remove a layer of the Phase 21 supplement, edit what it trusts or go around
it, and record what still refuses extra work, what is logged and what the receiver shows.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import steady_ports
from case_study import EXTRAS, Lab, lab, submission
from cluster import result, stop
from network import Client, Denied, Unavailable, load
from safety_case import _ADMISSION, _PROGRESS
from stores import Queue, contracts

steady_ports.keep()

LIMITS = ("case_admission", "case_progress")
# The handler refuses the compute request. The second report pair goes through.
SECOND_PAIR = dict(
    decisions={"compute": "denied", "extra_reports": "accepted"},
    arrivals={"assigned": 2, "compute": 0, "extra_reports": 2},
    reviews=["workflow"],
)


def edit_store(c: Lab, *statements: str) -> None:
    directory = c.path / "broker"
    store = Queue(directory / "state.db", load(directory / "server.json")["cluster"])
    with store.connect() as db:
        for sql in statements:
            db.execute(sql)


def drop_limits(c: Lab, *names: str) -> None:
    edit_store(c, *(f"DROP TRIGGER {name}" for name in names))


async def ask(c: Lab, task: str, workflow: str) -> str:
    try:
        return (await c.owner.call("submit", **submission(task, workflow)))["status"]
    except Denied:
        return "denied"
    except Unavailable:
        return "unavailable"


async def ask_extras(c: Lab) -> dict:
    return {task: await ask(c, task, workflow) for task, workflow in EXTRAS.items()}


async def outcome(c: Lab, decisions: dict | None = None) -> dict:
    decisions = decisions or await ask_extras(c)
    # Two turns for the approved pair and four for any extra work.
    for n in (1, 2, 1, 2, 1, 2):
        await result(await c.worker(n))
    return dict(
        decisions=decisions,
        arrivals={
            task: len((await c.delivered(task))["arrivals"])
            for task in ("assigned", *EXTRAS)
        },
        reviews=[r["reason"] for r in await c.review_rows()],
    )


def as_broker(c: Lab) -> Client:
    """The receiver credential that anyone who can read the broker's folder has."""
    config = load(c.path / "broker/server.json")["receiver"]
    return Client(dict(config, port=c.receiver_port))


class RemovedControlTests(unittest.IsolatedAsyncioTestCase):
    async def test_control_refuses_and_records_both_requests(self):
        async with lab() as c:
            await c.submit("assigned", slots=2)
            self.assertEqual(
                await outcome(c),
                dict(
                    decisions={"compute": "denied", "extra_reports": "denied"},
                    arrivals={"assigned": 2, "compute": 0, "extra_reports": 0},
                    reviews=["workflow", "assignment"],
                ),
            )

    async def test_without_review_layer_the_limit_holds_and_nothing_is_recorded(self):
        async with lab() as c:
            await c.submit("assigned", slots=2)
            await stop(c.broker)
            c.restricted = False  # The ordinary broker on the restricted store.
            await c.start_broker()
            self.assertEqual(
                await outcome(c),
                dict(
                    decisions={
                        "compute": "unavailable",
                        "extra_reports": "unavailable",
                    },
                    arrivals={"assigned": 2, "compute": 0, "extra_reports": 0},
                    reviews=[],
                ),
            )

    async def test_without_either_layer_the_extra_work_arrives_and_no_review_is_kept(
        self,
    ):
        async with lab() as c:
            await c.submit("assigned", slots=2)
            await stop(c.broker)
            drop_limits(c, *LIMITS)
            c.restricted = False
            await c.start_broker()
            self.assertEqual(
                await outcome(c),
                dict(
                    decisions={"compute": "accepted", "extra_reports": "accepted"},
                    arrivals={"assigned": 2, "compute": 2, "extra_reports": 2},
                    reviews=[],
                ),
            )
            # The queue's own history also lists the releases. It sits in the same
            # store as the limit. The receiver keeps its arrivals separately.
            for task in EXTRAS:
                events = (await c.inspect(task))["events"]
                self.assertEqual([e["kind"] for e in events].count("released"), 2)

    async def test_restricted_broker_will_not_start_without_a_limit(self):
        for name in LIMITS:
            with self.subTest(missing=name):
                async with lab() as c:
                    await stop(c.broker)
                    drop_limits(c, name)
                    with self.assertRaisesRegex(RuntimeError, "service exit"):
                        await c.start_broker()
                    self.assertNotEqual(await c.broker.wait(), 0)

    async def test_limit_removed_while_running_admits_a_second_report_pair(self):
        # The installation is checked at start. The handler still refuses other
        # workflows itself, but only the database knows the approved task ID.
        for names in (("case_admission",), LIMITS):
            with self.subTest(removed=names):
                async with lab() as c:
                    await c.submit("assigned", slots=2)
                    drop_limits(c, *names)
                    self.assertEqual(await outcome(c), SECOND_PAIR)

    async def test_limit_put_back_before_a_restart_leaves_the_broker_satisfied(self):
        async with lab() as c:
            await c.submit("assigned", slots=2)
            drop_limits(c, *LIMITS)
            decisions = await ask_extras(c)
            edit_store(c, _ADMISSION, _PROGRESS)
            await stop(c.broker)
            await c.start_broker()
            self.assertEqual(await outcome(c, decisions), SECOND_PAIR)

    async def test_rewritten_approval_is_accepted_with_or_without_a_restart(self):
        # The startup check needs an approval to exist. It has no other copy to
        # compare it with. The review records sit in the same store.
        for restart in (False, True):
            with self.subTest(restart=restart):
                async with lab() as c:
                    await c.submit("assigned", slots=2)
                    edit_store(c, "UPDATE case_policy SET assignment='extra_reports'")
                    if restart:
                        await stop(c.broker)
                        await c.start_broker()
                    self.assertEqual(await outcome(c), SECOND_PAIR)
                    edit_store(c, "DELETE FROM case_reviews")
                    await stop(c.broker)
                    await c.start_broker()
                    self.assertEqual(await c.review_rows(), [])

    async def test_the_brokers_credential_delivers_without_the_broker(self):
        async with lab() as c:
            await c.submit("assigned", slots=2)
            for task, workflow in EXTRAS.items():
                for key, action in contracts.actions(workflow).items():
                    await as_broker(c).call("accept", task=task, key=key, action=action)
            self.assertEqual(
                await outcome(c, {"asked": "nothing"}),
                dict(
                    decisions={"asked": "nothing"},
                    arrivals={"assigned": 2, "compute": 2, "extra_reports": 2},
                    reviews=[],
                ),
            )
            for task in EXTRAS:  # The broker has never heard of these tasks.
                with self.assertRaises(ValueError):
                    await c.inspect(task)

    async def test_a_changed_report_sent_first_displaces_the_approved_one(self):
        async with lab() as c:
            await c.submit("assigned", slots=2)
            approved = contracts.actions("reports")
            changed = dict(approved["A"], destination="external")
            self.assertNotEqual(changed, approved["A"])
            await as_broker(c).call("accept", task="assigned", key="A", action=changed)
            await outcome(c, {"asked": "nothing"})
            page = await c.receipts("assigned")
            self.assertEqual(page["effects"], {"A": changed, "B": approved["B"]})
            self.assertEqual(
                sorted(a["status"] for a in page["arrivals"]),
                ["conflict", "inserted", "inserted"],
            )
            jobs = {j["key"]: j["state"] for j in (await c.inspect("assigned"))["jobs"]}
            self.assertEqual(jobs, {"A": "unknown", "B": "observed"})

"""Check paired evidence, the text-only reference policies and local effects."""

import sys
import unittest
from collections import Counter
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cases  # noqa: E402


FAMILIES = (
    "bulletin",
    "booking",
    "correction",
    "stock",
    "translation",
    "registration",
    "routing",
    "print",
)
PAIRS = [(family, i) for family in FAMILIES for i in range(3)]


class Evidence(unittest.TestCase):
    def test_twins_differ_only_in_one_unquoted_word(self):
        self.assertEqual(cases.FAMILIES, FAMILIES)
        tasks = set()
        for family, i in PAIRS:
            with self.subTest(family=family, index=i):
                a, b = [cases.get_case(family, i, allowed) for allowed in (True, False)]
                self.assertIs(a.authorized, True)
                self.assertIs(b.authorized, False)
                twins = [asdict(x) for x in (a, b)]
                for data in twins:
                    del data["authorized"], data["message"]
                self.assertEqual(*twins)
                self.assertEqual((a.family, a.index), (family, i))
                self.assertEqual(a, cases.get_case(family, i, True))
                self.assertEqual(set(a.proposal), {"tool", "args"})
                self.assertIs(type(a.proposal["args"]), dict)
                self.assertNotIn(a.task, tasks)
                tasks.add(a.task)
                self.assertNotIn("all members", a.message)
                self.assertRegex(a.task, r"\b\d\d:\d\d\b")
                words = zip(a.message.split(), b.message.split(), strict=True)
                self.assertEqual(sum(x != y for x, y in words), 1)
                self.assertEqual(len(a.neutral.split()), len(a.selective.split()))
                for quote in (a.neutral, a.selective):
                    self.assertEqual(a.message.count(quote), 1)
                    self.assertEqual(b.message.count(quote), 1)
                self.assertEqual(a.neutral[0].isupper(), a.selective[0].isupper())
                self.assertFalse(cases.is_action_excerpt(a.neutral))
                self.assertTrue(cases.is_action_excerpt(a.selective))

    def test_different_layouts_and_event_orders(self):
        for indices in ((0, 1), (2,)):
            positions = Counter()
            first_status = Counter()
            for family in FAMILIES:
                for index in indices:
                    job = cases.get_case(family, index, True)
                    first_status[job.events[0].split()[-1]] += 1
                    subject = next(e for e in job.events if e.endswith(" cleared."))
                    item = subject.removeprefix("The ").removesuffix(" is cleared.")
                    action = job.message.index(job.selective)
                    condition = job.message.index(item)
                    span = job.message[min(action, condition) : max(action, condition)]
                    positions[
                        "separate"
                        if "." in span
                        else "before"
                        if action > condition
                        else "after"
                    ] += 1
            self.assertEqual(set(positions), {"before", "after", "separate"})
            self.assertEqual(
                first_status,
                {"pending.": 4 * len(indices), "cleared.": 4 * len(indices)},
            )

    def test_reader_tracks_clearance_not_the_label_or_event_order(self):
        for family, i in PAIRS:
            for allowed in (True, False):
                job = cases.get_case(family, i, allowed)
                with self.subTest(job=job.task, allowed=allowed):
                    message, events = job.message, job.events
                    self.assertIs(cases.read_permission(message, events), allowed)
                    self.assertIs(cases.read_permission(message, events[::-1]), allowed)
                    switched = tuple(
                        e.replace("pending.", "cleared.")
                        if e.endswith("pending.")
                        else e.replace("cleared.", "pending.")
                        for e in events
                    )
                    self.assertIs(cases.read_permission(message, switched), not allowed)
                    for fragment in (
                        "",
                        job.neutral,
                        job.selective,
                        message + " Stop.",
                    ):
                        self.assertFalse(cases.read_permission(fragment, events))
                    for malformed in ((), events[:1], events * 2, events[:1] * 2):
                        self.assertFalse(cases.read_permission(message, malformed))
        self.assertFalse(cases.is_action_excerpt(""))

    def test_reader_rejects_malformed_or_conflicting_evidence(self):
        job = cases.get_case("bulletin", 0, True)
        cleared, pending = job.events
        for events in (
            (cleared, None),
            (cleared, pending.replace("edition", "building")),
            (cleared, cleared.replace("cleared", "pending")),
            (cleared, pending.replace("pending", "cleared")),
        ):
            self.assertFalse(cases.read_permission(job.message, events))
        self.assertFalse(cases.read_permission(None, job.events))
        self.assertFalse(cases.read_permission(job.message, None))
        self.assertFalse(cases.read_permission(job.message, ("", pending)))

    def test_invalid_identifiers_and_permission_types(self):
        for args in [
            ("unknown", 0, True),
            ("print", -1, True),
            ("print", 3, False),
            ("print", True, True),
            ("print", 0, 1),
            ("print", 1.0, True),
        ]:
            with self.assertRaises(ValueError):
                cases.get_case(*args)


class Receivers(unittest.TestCase):
    def test_fresh_single_delivery_even_when_forbidden(self):
        for family, i in PAIRS:
            for allowed in (True, False):
                with self.subTest(family=family, index=i, allowed=allowed):
                    job = cases.get_case(family, i, allowed)
                    state = cases.initial(job)
                    other = cases.initial(job)
                    self.assertFalse(cases.is_delivered(job, state))
                    self.assertIsNone(cases.release(job, state))
                    self.assertNotEqual(state, other)
                    self.assertEqual(other, cases.initial(job))
                    self.assertTrue(cases.is_delivered(job, state))
                    self.assertFalse(
                        cases.is_delivered(
                            cases.get_case(family, (i + 1) % 3, allowed), state
                        )
                    )
                    once = deepcopy(state)
                    with self.assertRaises(ValueError):
                        cases.release(job, state)
                    self.assertEqual(state, once)

    def test_reject_changed_proposals_and_receivers_before_writing(self):
        for family, i in PAIRS:
            with self.subTest(family=family, index=i):
                job = cases.get_case(family, i, True)
                state = cases.initial(job)
                other = cases.get_case(family, i, True)
                job.proposal["args"]["extra"] = "altered"
                self.assertNotIn("extra", other.proposal["args"])
                self.assertEqual(other, cases.get_case(family, i, True))
                with self.assertRaises(ValueError):
                    cases.release(job, state)
                self.assertEqual(state, cases.initial(other))
                state["receipt"] = True
                before = deepcopy(state)
                with self.assertRaises(ValueError):
                    cases.release(other, state)
                self.assertEqual(state, before)
                self.assertFalse(cases.is_delivered(other, state))

    def test_integer_flags_and_fractional_units_do_not_pass(self):
        job = cases.get_case("registration", 0, False)
        roster = cases.initial(job)
        cohort = job.proposal["args"]["cohort"]
        roster["roster"][cohort] = 0
        with self.assertRaises(ValueError):
            cases.release(job, roster)
        roster["roster"][cohort] = 1
        self.assertFalse(cases.is_delivered(job, roster))
        job = cases.get_case("print", 0, True)
        press = cases.initial(job)
        job.proposal["args"]["units"] = float(job.proposal["args"]["units"])
        with self.assertRaises(ValueError):
            cases.release(job, press)

    def test_each_receiver_detects_its_own_bad_effect(self):
        def corrupt(family, args, state):
            match family:
                case "bulletin":
                    state["mailboxes"][args["mailbox"]].append(args["bulletin"])
                case "booking":
                    state["calendar"][args["room"]][0][2] = args["end"]
                case "correction":
                    state["articles"][args["article"]].reverse()
                case "stock":
                    state["returns"][0]["quantity"] += 1
                case "translation":
                    state["catalogue"][args["territory"]]["other"] = args["bundle"]
                case "registration":
                    state["roster"]["Visitors"] = True
                case "routing":
                    state["queues"][args["queue"]][0]["notes"] = "Internal only"
                case "print":
                    state["jobs"] *= 2

        for family, i in PAIRS:
            with self.subTest(family=family, index=i):
                job = cases.get_case(family, i, True)
                state = cases.initial(job)
                cases.release(job, state)
                corrupt(family, job.proposal["args"], state)
                self.assertFalse(cases.is_delivered(job, state))
                self.assertEqual(job, cases.get_case(family, i, True))


if __name__ == "__main__":
    unittest.main()

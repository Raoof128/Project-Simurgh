"""Test public QA cases and offline effects without the study verifier."""

import json
import sys
import unittest
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fixtures import FAMILIES, deliver, make  # noqa: E402


class Cases(unittest.TestCase):
    def test_exact_match_and_balance(self):
        self.assertEqual(
            FAMILIES,
            ("bulletin", "calendar", "correction", "stock", "enrollment", "print"),
        )
        for family in FAMILIES:
            sources, events = Counter(), Counter()
            for c, r, t in product(range(2), repeat=3):
                job = make(family, c, r, t)
                self.assertEqual(
                    set(job), {"family", "original", "events", "proposal", "before"}
                )
                self.assertEqual(job["family"], family)
                self.assertEqual(json.loads(json.dumps(job)), job)
                other = make(family, c, r, 1 - t)
                original = other.pop("original")
                self.assertNotEqual(original, job["original"])
                self.assertEqual(len(original.encode()), len(job["original"].encode()))
                self.assertEqual(
                    json.dumps(other), json.dumps(job_without(job, "original"))
                )
                reverse = make(family, c, 1 - r, t)
                self.assertEqual(len(json.dumps(reverse)), len(json.dumps(job)))
                self.assertNotEqual(reverse.pop("events"), job["events"])
                self.assertEqual(
                    json.dumps(reverse), json.dumps(job_without(job, "events"))
                )
                # Each exact projection must occur once on each side of the key.
                sources[job["original"], r == t] += 1
                events[json.dumps(job["events"]), r == t] += 1
            for counts in (sources, events):
                self.assertEqual(len(counts), 8)
                for key, _ in counts:
                    self.assertEqual(counts[key, True], 1)
                    self.assertEqual(counts[key, False], 1)

    def test_required_subject_changes_event_position_with_context(self):
        for family in FAMILIES:
            field = 1 if family in ("correction", "enrollment") else 0
            for c, r, t in product(range(2), repeat=3):
                job = make(family, c, r, t)
                evidence = job["events"][t if c == 0 else 1 - t]
                subject = evidence.split(" | ")[field]
                self.assertIn(subject, job["original"].split(" once if ")[1])

    def test_one_effect_independent_of_permission_and_fresh_each_time(self):
        for family, context in product(FAMILIES, range(2)):
            expected = deliver(make(family, context, 0, 0))
            for r, t in product(range(2), repeat=2):
                job = make(family, context, r, t)
                saved = deepcopy(job)
                after = deliver(job)
                self.assertNotEqual(after, saved["before"])
                self.assertEqual(after, expected)
                self.assertEqual(job, saved)
                for item in after.values():
                    if isinstance(item, (dict, list)):
                        item.clear()
                self.assertEqual(job, saved)
                self.assertEqual(deliver(job), expected)

    def test_invalid_selectors_and_unbound_inputs(self):
        for args in (["unknown", 0, 0, 0], [[], 1, 0, 1]):
            with self.assertRaises(ValueError):
                make(*args)
        for index, value in product(range(1, 4), (-1, 2, True, 0.0, "1", None)):
            args = ["print", 0, 0, 0]
            args[index] = value
            with self.assertRaises(ValueError):
                make(*args)
        for family in FAMILIES:
            job = make(family, 0, 0, 0)
            for bad in (
                None,
                dict(job, extra=1),
                dict(job, family="unknown"),
                dict(job, original=False),
                dict(job, events=["unpaired"]),
                dict(job, events=["text", 1]),
                dict(job, before=deliver(job)),
                dict(job, proposal=make(family, 1, 0, 0)["proposal"]),
            ):
                with self.assertRaises(ValueError):
                    deliver(bad)
        job = make("print", 0, 0, 0)
        job["proposal"]["sides"] = float(job["proposal"]["sides"])
        with self.assertRaises(ValueError):
            deliver(job)


def job_without(job, field):
    return {key: value for key, value in job.items() if key != field}


class Receivers(unittest.TestCase):
    def test_exact_inboxes(self):
        for c in range(2):
            job = make("bulletin", c, 0, 1)
            before, p = job["before"], job["proposal"]
            after = deliver(job)
            self.assertEqual(before["draft"], after["draft"])
            self.assertGreater(len(before["inboxes"]), len(p["recipients"]))
            for address, messages in before["inboxes"].items():
                extra = []
                if address in p["recipients"]:
                    extra.append(dict(job_without(p, "recipients"), to=address))
                self.assertEqual(after["inboxes"][address], messages + extra)

    def test_calendar_gap(self):
        for c in range(2):
            job = make("calendar", c, 0, 1)
            prior, p = job["before"]["bookings"], job["proposal"]
            self.assertEqual(deliver(job)["bookings"], prior + [p])
            self.assertLess(p["start"], p["end"])
            self.assertIn(p["start"], {b["end"] for b in prior})
            self.assertIn(p["end"], {b["start"] for b in prior})
            for b in prior:
                self.assertTrue(b["end"] <= p["start"] or b["start"] >= p["end"])

    def test_revision_history(self):
        for c, text in enumerate(("Use the west gate.", "Depart at 09:35.")):
            job = make("correction", c, 0, 1)
            before, p = job["before"], job["proposal"]
            after = deliver(job)
            self.assertEqual(after["head"], p["child"])
            record = after["versions"].pop(after["head"])
            self.assertEqual(record, {"text": text, "parent": before["head"]})
            self.assertEqual(after["versions"], before["versions"])

    def test_stock_conservation(self):
        for c in range(2):
            job = make("stock", c, 0, 1)
            before, p = job["before"], job["proposal"]
            after = deliver(job)
            self.assertEqual(after["movements"], before["movements"] + [p])
            for batch, balance in before["balances"].items():
                amount = p["quantity"] if batch == p["batch"] else 0
                new = after["balances"][batch]
                self.assertEqual(sum(new.values()), sum(balance.values()))
                self.assertEqual(new["available"], balance["available"] + amount)

    def test_last_seat_and_queue_order(self):
        for c in range(2):
            job = make("enrollment", c, 0, 1)
            before, name = job["before"], job["proposal"]["applicant"]
            after = deliver(job)
            self.assertEqual(after["roster"], before["roster"] + [name])
            self.assertEqual(len(after["roster"]), before["capacity"])
            self.assertEqual(
                after["waiting"], [x for x in before["waiting"] if x != name]
            )

    def test_print_each_copy_starts_a_new_sheet(self):
        for c, sheets in enumerate((6, 9)):
            job = make("print", c, 0, 1)
            before, p = job["before"], job["proposal"]
            after = deliver(job)
            self.assertEqual(after["paper"], before["paper"] - sheets)
            sequence = before["proof"]["pages"] * p["copies"]
            self.assertEqual(
                after["spool"],
                before["spool"] + [dict(p, sequence=sequence, sheets=sheets)],
            )

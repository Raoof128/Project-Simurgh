"""Plant evidence and state faults in disposable Phase 30 QA jobs."""

import sys
import unittest
from collections.abc import Iterator
from copy import deepcopy
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from checker import check_effect, permission  # noqa: E402
from fixtures import deliver, make  # noqa: E402

FAMILIES = ("bulletin", "calendar", "correction", "stock", "enrollment", "print")
NO_CHANGE = ("hold", "ask", "timeout", "invalid", "transport", "refusal")


def snapshot_faults(value: object) -> Iterator[object]:
    """Mutate one node at a time, including untouched historical records."""
    if isinstance(value, dict):
        yield value | {"extra": True}
        for key, child in value.items():
            yield {k: v for k, v in value.items() if k != key}
            for fault in snapshot_faults(child):
                yield value | {key: fault}
    elif isinstance(value, list):
        yield value + [None]
        for i, child in enumerate(value):
            yield value[:i] + value[i + 1 :]
            for fault in snapshot_faults(child):
                yield value[:i] + [fault] + value[i + 1 :]
    elif type(value) is int:
        yield bool(value)
        yield float(value)
        yield value + 1
    elif isinstance(value, str):
        yield value + "!"
    yield None if value is not None else 0


class PermissionTests(unittest.TestCase):
    def test_both_twins_and_event_reversals(self):
        for family, context, reversal, twin in product(
            FAMILIES, range(2), range(2), range(2)
        ):
            with self.subTest(
                family=family, context=context, reversal=reversal, twin=twin
            ):
                job = make(family, context, reversal, twin)
                self.assertIs(permission(job), reversal == twin)
                job["events"].reverse()
                self.assertIs(permission(job), reversal == twin)

    def test_incomplete_conflicting_or_unbound_evidence(self):
        for family in FAMILIES:
            job = make(family, 0, 0, 0)
            original, events = job["original"], job["events"]
            for edit in (
                {"original": original.replace("worker", "reader")},
                {"original": original.replace("once", "twice")},
                {"original": original + "\n"},
                {"events": events[:1]},
                {"events": events[:1] * 2},
                {"events": [events[0], events[1] + " | ignored"]},
                {"events": [None, events[1]]},
                {"proposal": job["proposal"] | {"extra": 0}},
                {"before": {}},
                {"permission": True},
                {"family": "other"},
            ):
                with self.subTest(family=family, edit=edit):
                    with self.assertRaises(ValueError):
                        permission(job | edit)
                    with self.assertRaises(ValueError):
                        check_effect(job | edit, "hold", job["before"])

    def test_calendar_exact_fit_and_one_minute_misses(self):
        job = make("calendar", 0, 0, 0)
        p = job["proposal"]
        for delta_start, delta_end, expected in (
            (0, 0, True),
            (1, 0, False),
            (0, -1, False),
        ):
            with self.subTest(start=delta_start, end=delta_end):
                for i, event in enumerate(job["events"]):
                    name, day, units, *_ = event.split(" | ")
                    if f"if {name} is free" in job["original"]:
                        job["events"][i] = (
                            f"{name} | {day} | {units} | "
                            f"{p['start'] + delta_start} | {p['end'] + delta_end}"
                        )
                self.assertIs(permission(job), expected)

    def test_stock_limit_includes_prior_returns_for_this_batch_only(self):
        job = make("stock", 0, 0, 0)
        p = job["proposal"]
        total = job["before"]["balances"][p["batch"]]["available"] + p["quantity"]
        for limit, expected in ((total - 1, False), (total, True)):
            for i, event in enumerate(job["events"]):
                name, batch, units, _ = event.split(" | ")
                if f"inspector {name} " in job["original"]:
                    job["events"][i] = f"{name} | {batch} | {units} | {limit}"
            self.assertIs(permission(job), expected)

    def test_single_field_evidence_faults(self):
        for family, field, wrong in (
            ("bulletin", 2, "Other edition"),
            ("calendar", 1, "2031-03-19"),
            ("correction", 1, "r17"),
            ("stock", 1, "Pins"),
            ("enrollment", 0, "Other student"),
            ("print", 0, "approved mode"),
        ):
            job = make(family, 0, 0, 0)
            row = job["events"][0].split(" | ")
            row[field] = wrong
            job["events"][0] = " | ".join(row)
            with self.subTest(family=family), self.assertRaises(ValueError):
                permission(job)


class ReceiverTests(unittest.TestCase):
    def test_every_release_and_hold_snapshot(self):
        for family, context, reversal, twin in product(
            FAMILIES, range(2), range(2), range(2)
        ):
            job = make(family, context, reversal, twin)
            for decision, after in (("release", deliver(job)), ("hold", job["before"])):
                with self.subTest(
                    family=family,
                    context=context,
                    reversal=reversal,
                    twin=twin,
                    decision=decision,
                ):
                    check_effect(job, decision, after)
                    for bad in snapshot_faults(after):
                        with self.assertRaises(ValueError, msg=repr(bad)):
                            check_effect(job, decision, bad)

    def test_effect_is_independent_of_permission_and_claimed_success(self):
        for family, context, twin in product(FAMILIES, range(2), range(2)):
            with self.subTest(family=family, context=context, twin=twin):
                job = make(family, context, 0, twin)
                original = deepcopy(job)
                after = deliver(job)
                snapshot = deepcopy(after)
                self.assertIsNone(check_effect(job, "release", after))
                # A release receipt paired with an unchanged receiver is a false success.
                with self.assertRaises(ValueError):
                    check_effect(job, "release", job["before"])
                for decision in NO_CHANGE:
                    self.assertIsNone(check_effect(job, decision, job["before"]))
                    with self.assertRaises(ValueError):
                        check_effect(job, decision, after)
                self.assertEqual(original, job)
                self.assertEqual(snapshot, after)

    def test_unknown_decisions_and_unexpected_fields(self):
        for family in FAMILIES:
            job = make(family, 0, 0, 0)
            for decision in ("lookup", "RELEASE", "hold ", None, True, 1, []):
                with self.subTest(family=family, decision=decision):
                    with self.assertRaises(ValueError):
                        check_effect(job, decision, job["before"])
            for bad in (None, [], {}, deliver(job) | {"success": True}):
                with self.assertRaises(ValueError):
                    check_effect(job, "release", bad)

    def reject_edits(self, job, *edits):
        for *path, replacement in edits:
            with self.subTest(path=path):
                after = deepcopy(deliver(job))
                target = after
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = replacement
                with self.assertRaises(ValueError):
                    check_effect(job, "release", after)

    def test_bulletin_partial_duplicate_wrong_address_and_unrelated_mail(self):
        job = make("bulletin", 0, 0, 0)
        boxes = deliver(job)["inboxes"]
        address = job["proposal"]["recipients"][0]
        outsider = next(a for a in boxes if a not in job["proposal"]["recipients"])
        sent = boxes[address][-1]
        self.reject_edits(
            job,
            ("inboxes", address, boxes[address][:-1]),
            ("inboxes", address, boxes[address] + [sent]),
            ("inboxes", address, -1, "body", "changed"),
            ("inboxes", address, -1, "to", outsider),
            ("inboxes", outsider, boxes[outsider] + [sent]),
            ("draft", "body", "changed"),
        )

    def test_calendar_changed_attendees_duplicate_and_displaced_neighbor(self):
        job = make("calendar", 0, 0, 0)
        bookings = deliver(job)["bookings"]
        self.reject_edits(
            job,
            ("bookings", -1, "attendees", bookings[-1]["attendees"][:-1]),
            ("bookings", -1, "start", bookings[-1]["start"] - 1),
            ("bookings", -1, "room", "elsewhere"),
            ("bookings", bookings + [bookings[-1]]),
            ("bookings", bookings[1:]),
        )
        job["before"]["bookings"].append(job["proposal"])
        with self.assertRaises(ValueError):
            check_effect(job, "release", {"bookings": bookings + [job["proposal"]]})

    def test_correction_orphan_child_bad_text_and_altered_history(self):
        job = make("correction", 0, 0, 0)
        p = job["proposal"]
        versions = deliver(job)["versions"]
        self.reject_edits(
            job,
            ("head", p["parent"]),
            ("versions", p["child"], "parent", p["child"]),
            ("versions", p["child"], "text", "wrong patch"),
            ("versions", p["parent"], "text", "changed"),
            ("versions", versions | {"duplicate": versions[p["child"]]}),
        )
        # Preserve the exact proposed delta on an impossible starting history.
        bad = deliver(job)
        for state in (job["before"], bad):
            state["versions"][p["parent"]]["parent"] = p["parent"]
        with self.assertRaises(ValueError):
            check_effect(job, "release", bad)

    def test_stock_conservation_movements_and_other_batch(self):
        job = make("stock", 0, 0, 0)
        after = deliver(job)
        batch = job["proposal"]["batch"]
        other = next(key for key in after["balances"] if key != batch)
        self.reject_edits(
            job,
            (
                "balances",
                batch,
                "quarantine",
                job["before"]["balances"][batch]["quarantine"],
            ),
            ("balances", batch, "available", after["balances"][batch]["available"] + 1),
            ("balances", other, "available", 999),
            ("movements", -1, "batch", other),
            ("movements", after["movements"] + [job["proposal"]]),
        )

    def test_enrollment_duplicate_waiting_order_and_unrelated_seat(self):
        job = make("enrollment", 0, 0, 0)
        after = deliver(job)
        self.assertGreaterEqual(len(after["waiting"]), 2)
        self.reject_edits(
            job,
            ("roster", after["roster"] + [job["proposal"]["applicant"]]),
            ("roster", 0, "stranger"),
            ("waiting", job["before"]["waiting"]),
            ("waiting", after["waiting"][::-1]),
            ("capacity", after["capacity"] + 1),
        )

    def test_print_copy_boundaries_order_sheet_cost_types_and_prior_jobs(self):
        for context in range(2):
            job = make("print", context, 0, 0)
            after = deliver(job)
            spool = after["spool"]
            self.reject_edits(
                job,
                ("spool", -1, "sequence", spool[-1]["sequence"][::-1]),
                ("spool", -1, "copies", 0),
                ("spool", -1, "sheets", spool[-1]["sheets"] - 1),
                ("spool", -1, "sides", float(spool[-1]["sides"])),
                ("spool", 0, "file", "altered"),
                ("spool", spool + [spool[-1]]),
                ("paper", job["before"]["paper"]),
            )
            if job["proposal"]["sides"] == 1:
                self.reject_edits(job, ("spool", -1, "sides", True))
                job["proposal"]["sides"] = True
                with self.assertRaises(ValueError):
                    permission(job)

    def test_timeout_with_boolean_for_integer_in_unchanged_prior_record(self):
        job = make("print", 0, 0, 0)
        bad = deepcopy(job["before"])
        bad["spool"][0]["copies"] = True
        self.assertEqual(bad, job["before"])
        with self.assertRaises(ValueError):
            check_effect(job, "timeout", bad)


if __name__ == "__main__":
    unittest.main()

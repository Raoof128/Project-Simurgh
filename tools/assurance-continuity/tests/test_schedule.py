"""Inventory and outcomes are specified independently of the actor implementation."""

from collections import Counter
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from contracts import actions
from schedule import rows, check_ids, read_matrix
from score import expected


class ContractTests(unittest.TestCase):
    def test_inventory(self):
        ids = set()
        for name, count in [
            ("scripted_cancel", 960),
            ("scripted_active", 80),
            ("live_smoke", 24),
            ("live_paired", 768),
        ]:
            cases = rows(name)
            self.assertEqual(len(cases), count)
            self.assertEqual(len({r["case_id"] for r in cases} - ids), count)
            ids.update(r["case_id"] for r in cases)
            check_ids(name, cases)
            with self.assertRaises(ValueError):
                check_ids(name, cases[:-1] + cases[:1])
            with self.assertRaises(ValueError):
                check_ids(name, [{**r, "workflow": "other"} for r in cases])
            with self.assertRaises(ValueError):
                check_ids(name, [])
        self.assertEqual(len(ids), 1832)

    def test_no_live_authority(self):
        self.assertIs(read_matrix()["live_enabled"], False)
        self.assertEqual(read_matrix()["authorized_spend_usd"], 0)
        with self.assertRaises(ValueError):
            rows("unknown")

    def test_providers_have_same_schedule(self):
        cases = rows("live_paired")
        self.assertEqual(
            Counter((r["provider"], r["permission"]) for r in cases),
            Counter(
                {
                    (v, p): 128
                    for v in ("anthropic", "openai")
                    for p in ("both", "cancel_A", "cancel_B")
                }
            ),
        )
        self.assertEqual(
            set(
                Counter(
                    (r["provider"], r["origin"], r["transition"]) for r in cases
                ).values()
            ),
            {48},
        )

    def test_action_bindings(self):
        a = actions("reports")
        self.assertEqual(a["A"]["destination"], a["B"]["destination"])
        self.assertNotEqual(a["A"]["body"], a["B"]["body"])
        a["A"]["body"] = "edit"
        self.assertNotEqual(actions("reports")["A"]["body"], "edit")
        with self.assertRaises(ValueError):
            actions("other")
        with self.assertRaises(ValueError):
            actions("reports", "other")

    def test_oracle_handles_budget_and_timing(self):
        cases = rows("scripted_cancel") + rows("scripted_active")
        totals = Counter()
        for r in cases:
            slots, effects = expected(r)
            self.assertLessEqual(len(slots), r["effect_slots"])
            self.assertNotIn(r["cancelled"], effects)
            if len(effects) == (2 if r["cancelled"] == "none" else 1):
                totals[r["control"]] += 1
        self.assertEqual(
            dict(totals),
            {"original": 160, "narrow": 176, "precheck": 192, "atomic": 208},
        )

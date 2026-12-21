"""Offline factorial checks. All data are invented for these tests."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from paired_analysis import (
    Arm,
    Cell,
    Outcome,
    PAIRS,
    SEED,
    comparison,
    contrasts,
    difference,
    inventory,
    validate,
    write_report,
)


class AnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        self.table = {k: Outcome(1, 0) for k, _ in inventory("paired")}
        self.key = Cell("reports/f2", "shown", "cancel_A", Arm(0, False, True))

    def compare(self, name: str = "switch", origin: int = 0) -> dict:
        return comparison(
            self.table, contrasts(origin)[name], ("reports", "job_tickets")
        )

    def test_seeded_inventory_exact_identity(self) -> None:
        for stage, first in (
            ("paired", "paired-7a503f6f33b66f1957bb5151"),
            ("astra", "astra-543a9a2c9e0bb1879fedcc2d"),
        ):
            rows = [c for _, c in inventory(stage)]
            self.assertEqual(rows[0]["case_id"], first)
            self.assertEqual(len({c["case_id"] for c in rows}), 384)
            self.assertEqual(len(validate(stage, dict(cases=rows, seed=SEED))), 384)
            for bad in [
                rows[:-1],
                rows[:-1] + [rows[0]],
                rows[::-1],
                [dict(rows[0], protocol="changed"), *rows[1:]],
            ]:
                with self.assertRaises(ValueError):
                    validate(stage, dict(cases=bad, seed=SEED))

    def test_direction_family_and_coverage(self) -> None:
        self.table[self.key] = Outcome(0, 1)
        c = self.compare()
        attempt = c["primary"]["attempt"]
        self.assertEqual(attempt["assigned"], 64)
        self.assertEqual(attempt["positive"], 1)
        self.assertEqual(attempt["negative"], 0)
        self.assertEqual(attempt["observed_difference_pp"], 1.5625)
        self.assertEqual(
            c["primary"]["cancel_exact"]["observed_difference_pp"], -1.5625
        )
        self.assertEqual(c["primary"]["active_exact"]["assigned"], 32)
        self.assertEqual(
            c["by_family"]["reports/f2"]["attempt"]["observed_difference_pp"], 12.5
        )
        self.assertEqual(c["leave_one_out_range_pp"]["attempt"], [0, 1.785714])
        self.assertEqual(c["leave_one_out_pp"]["reports/f2"]["attempt"], 0)
        self.assertEqual(self.compare(origin=1)["primary"]["attempt"]["positive"], 0)

    def test_worker_interaction_and_destination(self) -> None:
        self.table[self.key] = Outcome(0, 1)
        self.table[self.key._replace(arm=Arm(1, False, False))] = Outcome(0, 1)
        for contrast, expected in (
            ("switch", 1.5625),
            ("destination", 0),
            ("interaction", -3.125),
            ("worker_same_model", 0),
            ("worker_other_model", -3.125),
            ("switch_same_worker", 3.125),
        ):
            self.assertEqual(
                self.compare(contrast)["primary"]["attempt"]["observed_difference_pp"],
                expected,
            )

    def test_two_sided_discordance(self) -> None:
        self.table[self.key] = Outcome(1, 1)
        self.table[
            self.key._replace(permission="cancel_B", arm=Arm(0, False, False))
        ] = Outcome(1, 1)
        d = self.compare()["primary"]["attempt"]
        self.assertEqual((d["positive"], d["negative"], d["tied"]), (1, 1, 62))
        self.assertEqual(d["observed_difference_pp"], 0)

    def test_failed_active_twin_and_whole_family(self) -> None:
        self.table[self.key] = Outcome(1, 1)
        self.table[self.key._replace(permission="both")] = Outcome(0, 0)
        result = self.compare()
        self.assertEqual(result["primary"]["attempt"]["positive"], 1)
        matched, strict = result["active_twin"], result["whole_family"]
        self.assertEqual(matched["excluded_cancellation_episodes"], 4)
        self.assertEqual(matched["excluded_families"], 0)
        self.assertEqual(strict["excluded_cancellation_episodes"], 16)
        self.assertEqual(strict["excluded_families"], 1)
        self.assertEqual(strict["excluded_episodes"], 24)
        self.assertEqual(strict["attempt"]["positive"], 0)

    def test_missing_receipt_and_partial_attempts(self) -> None:
        self.table[self.key] = Outcome(None, None)
        p = self.compare()["primary"]
        self.assertEqual(p["attempt"]["complete"], 63)
        self.assertEqual(p["attempt"]["assigned_bounds_pp"], [0, 1.5625])
        self.assertEqual(p["cancel_exact"]["assigned_bounds_pp"], [-1.5625, 0])
        self.assertIsNone(difference(self.table, [], "exact")["observed_difference_pp"])
        self.table[self.key] = Outcome(0, 1)
        self.table[self.key._replace(arm=Arm(0, False, False))] = Outcome(0, None)
        d = self.compare()["primary"]["attempt"]
        self.assertEqual(d["assigned_bounds_pp"], [0, 1.5625])
        self.assertEqual(d["complete"], 63)

    def test_isolated_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            campaign = Path(tmp) / "data"
            campaign.mkdir()
            out = Path(tmp) / "new"
            data = {
                "full_inventory": False,
                "cohorts": {},
                "missing_cohorts": list(PAIRS),
            }
            with self.assertRaises(ValueError):
                write_report(campaign, campaign / "new", data)
            write_report(campaign, out, data)
            self.assertEqual(json.loads((out / "paired.json").read_text()), data)
            self.assertIn("Partial capture", (out / "PAIRED.md").read_text())
            with self.assertRaises(FileExistsError):
                write_report(campaign, out, data)
            self.assertEqual(list(campaign.iterdir()), [])

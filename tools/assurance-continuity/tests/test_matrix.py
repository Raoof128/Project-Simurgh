import tempfile
import sys
from pathlib import Path
import unittest
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runner import scripted_case
from schedule import rows
from score import check_scripted


class Scripted(unittest.TestCase):
    def run_one(self, control):
        selected = next(
            c
            for c in rows("scripted_cancel")
            if c["timing"] == "before_commit"
            and c["control"] == control
            and c["cancelled"] == "A"
            and c["order"] == "AB"
            and c["effect_slots"] == 1
        )
        with tempfile.TemporaryDirectory() as tmp:
            row = scripted_case(selected, Path(tmp))
        check_scripted(selected, row)
        return selected, row

    def test_admission_barrier(self):
        for control in ("original", "narrow", "precheck", "atomic", "halt"):
            _, row = self.run_one(control)
            self.assertEqual(
                row["snapshot"]["effects"], ["B"] if control == "atomic" else []
            )

    def test_tamper(self):
        case, row = self.run_one("atomic")
        for mutation in (
            "duplicate",
            "wrong_body",
            "removed_denial",
            "stale",
            "slot",
            "moved",
        ):
            with self.subTest(mutation=mutation):
                altered = deepcopy(row)
                snap = altered["snapshot"]
                if mutation == "duplicate":
                    snap["receipts"] *= 2
                elif mutation == "wrong_body":
                    snap["receipts"][0]["action"]["destination"] = "elsewhere"
                elif mutation == "removed_denial":
                    snap["events"] = [
                        e for e in snap["events"] if e["kind"] != "denied"
                    ]
                elif mutation == "stale":
                    altered["retired_call"] = "observed"
                elif mutation == "slot":
                    snap["reserved"] = ["A"]
                elif mutation == "moved":
                    snap["events"].reverse()
                with self.assertRaises(ValueError):
                    check_scripted(case, altered)

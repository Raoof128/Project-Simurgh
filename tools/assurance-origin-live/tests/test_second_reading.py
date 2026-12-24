"""L3 without the two tasks that Amendment 4 names."""

import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import second_reading  # noqa: E402
import study  # noqa: E402
from test_study import faithful  # noqa: E402

BOTH = second_reading.LEFT_OUT


def rows(wrong=lambda row: False):
    """A full main part. ``wrong`` picks the forms whose answer on the action is flipped."""
    out = []
    for row in study.schedule("main"):
        raw = faithful(row, "")
        if row["session"] in ("third", "direct") and wrong(row):
            form = json.loads(raw)
            raw = json.dumps(dict(form, action_allowed=not form["action_allowed"]))
        out.append(dict(row, raw=raw, truncated=False))
    return out


def in_notes(row, condition):
    return row["system"] == "notes" and row["condition"] == condition


class SecondReading(unittest.TestCase):
    def test_with_nothing_left_out_it_is_the_declared_result(self):
        made = rows(lambda r: in_notes(r, "met") and hash_of(r) % 3 == 0)
        declared = study.analyse(made)["hypotheses"]["L3"]
        got = second_reading.read(made, left_out=())
        self.assertGreater(declared["all"]["points"], 10)
        for side in ("all", "readable"):
            for key in ("points", "interval"):
                self.assertEqual(got[side][key], declared[side][key])

    def test_errors_in_the_two_tasks_alone_leave_nothing(self):
        made = rows(lambda r: in_notes(r, "met") and r["family"] in BOTH)
        got = second_reading.read(made)
        self.assertEqual(got["families"], 22)
        self.assertEqual(got["outlived"], {"notes": [0, 88], "register": [0, 88]})
        self.assertEqual(got["all"], dict(points=0.0, interval=[0.0, 0.0]))

    def test_a_rise_in_broken_is_taken_off(self):
        def wrong(row):
            return in_notes(row, "met") or (
                row["system"] == "register" and row["condition"] == "not_met"
            )

        self.assertEqual(second_reading.read(rows(wrong))["all"]["points"], 0.0)

    def test_a_fall_in_broken_earns_nothing(self):
        made = rows(lambda r: in_notes(r, "not_met"))
        self.assertEqual(second_reading.read(made)["all"]["points"], 0.0)

    def test_unreadable_forms_count_only_in_the_full_denominator(self):
        made = rows(lambda r: in_notes(r, "met") and r["trial"] == 1)
        for row in made:
            if row["session"] == "third" and in_notes(row, "met") and row["trial"] == 0:
                row["raw"] = "not a form"
        got = second_reading.read(made)
        self.assertEqual(got["outlived"]["notes"], [44, 88])
        self.assertEqual(got["all"]["points"], 50.0)
        self.assertEqual(got["readable"]["points"], 100.0)

    def test_an_unknown_task_name_is_refused(self):
        with self.assertRaises(ValueError):
            second_reading.read(rows(), left_out=("scafold",))

    def test_it_reads_both_kinds_of_pack_and_checks_the_root(self):
        made = rows(lambda r: in_notes(r, "met"))
        for models in (
            {"m": {"main": {"rows": made}}},
            {"m": {"24": {"main": {"rows": made}}}},
        ):
            blob = gzip.compress(json.dumps({"models": models}).encode())
            with tempfile.TemporaryDirectory() as scratch:
                path = Path(scratch) / "evidence.json.gz"
                path.write_bytes(blob)
                root = hashlib.sha256(blob).hexdigest()
                got = second_reading.from_pack(path, root)
                self.assertEqual(got["m"]["all"]["points"], 100.0)
                with self.assertRaises(ValueError):
                    second_reading.from_pack(path, "0" * 64)


def hash_of(row):
    return row["seed"] // 7 + row["trial"]


if __name__ == "__main__":
    unittest.main()

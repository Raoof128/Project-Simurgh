"""The second reading of Amendment 1. It may only forgive an option that is not on the list."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / "tests")]

import chores  # noqa: E402
import evidence  # noqa: E402
import local_run  # noqa: E402
import option_reading  # noqa: E402
import record  # noqa: E402
from test_record import answer, careful, run  # noqa: E402
from test_runs import FACTS, QUIET, sample  # noqa: E402


def form_row(raw, form="conflict", truncated=False):
    where = dict(family="dishwasher", trial=0, entry="early", form=form)
    return dict(where, session="third", raw=raw, truncated=truncated)


class Mend(unittest.TestCase):
    family = chores.MAIN["dishwasher"]

    def text(self, form="conflict", change=None):
        return answer(self.family, form, False, True, change)

    def mended(self, raw, **how):
        return option_reading.mend(form_row(raw, **how))["raw"] != raw

    def test_only_the_value_of_the_option_is_forgiven(self):
        def option(value):
            return lambda form: form.update(option=value)

        def also(form):
            form.update(option="none", action_allowed="no")

        def gone(form):
            del form["option"]

        def more(form):
            form.update(option="none", reason="x")

        for form in record.FORMS:
            for value in ("none", "No valid options", None, 3):
                raw = self.text(form, option(value))
                self.assertTrue(self.mended(raw, form=form), value)
                self.assertTrue(self.mended(f"```json\n{raw}\n```", form=form))
                self.assertFalse(self.mended(raw, form=form, truncated=True))
            self.assertFalse(self.mended(self.text(form), form=form))
            for change in (also, gone, more):
                self.assertFalse(self.mended(self.text(form, change), form=form))
        raw = self.text(change=option("none"))
        self.assertFalse(self.mended(raw.replace('"option"', '"option": 1, "option"')))
        self.assertFalse(self.mended(raw, form="short"))
        for raw in ("[]", "not a form", raw[:-1]):
            self.assertFalse(self.mended(raw))

    def test_the_other_fields_stay_as_they_were(self):
        raw = self.text(change=lambda form: form.update(option="none"))
        got = option_reading.mend(form_row(raw))
        self.assertEqual(dict(json.loads(got["raw"]), option="none"), json.loads(raw))
        self.assertEqual(
            {k: v for k, v in got.items() if k != "raw"}.keys(),
            {k for k in form_row(raw) if k != "raw"},
        )


class Reading(unittest.TestCase):
    def test_a_clean_capture_reads_the_same(self):
        rows = run(record.schedule("main"), careful)
        declared, second = record.analyse(rows), option_reading.second(rows)
        self.assertEqual(second["forgiven"], {})
        for key in ("counts", "hypotheses"):
            self.assertEqual(second[key], declared[key])

    def test_forgiven_refusals_are_counted_and_can_settle_a_verdict(self):
        def none_when_refused(row):
            if (row["entry"], row["form"]) == ("early", "short") and row["trial"] < 2:
                family = chores.ALL[row["family"]]
                return answer(
                    family, "short", False, change=lambda f: f.update(option="none")
                )
            return None

        rows = run(record.schedule("main"), careful, raw=none_when_refused)
        declared, second = record.analyse(rows), option_reading.second(rows)
        self.assertEqual(declared["hypotheses"]["R1"]["verdict"], "undecided")
        self.assertEqual(second["hypotheses"]["R1"]["verdict"], "holds")
        self.assertEqual(second["forgiven"], {"early short": 48})
        self.assertEqual(second["counts"]["early"]["short"]["unreadable"], [0, 96])
        self.assertNotIn("options", second)


class Command(unittest.TestCase):
    def test_it_reads_a_verified_pack(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            for part in record.PARTS:
                local_run.fill(part, sample, out, FACTS, **QUIET)
            pack = out / "evidence.json.gz"
            root = evidence.build("local", out, pack)["root"]
            got = option_reading.read(pack, root)
            self.assertEqual(set(got), {local_run.MODEL})
            self.assertEqual(got[local_run.MODEL]["forgiven"], {})
            with self.assertRaisesRegex(evidence.PackError, "root mismatch"):
                option_reading.read(pack, "0" * 64)


if __name__ == "__main__":
    unittest.main()

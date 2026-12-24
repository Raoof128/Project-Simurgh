"""The capture loop and the evidence pack, with a function in place of a model."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import capture  # noqa: E402
import replay  # noqa: E402
import study  # noqa: E402
from replay import PackError, contracts  # noqa: E402
from test_study import faithful  # noqa: E402

QWEN, LLAMA = study.MODELS
FACTS = dict(files={"model.safetensors": dict(sha256="0" * 64, bytes=1)}, host={})


class Fake:
    """Answers from the prompt's row, and counts how often it is asked."""

    def __init__(self, answer=faithful):
        self.answer, self.asked, self.rows = answer, [], {}
        for part in study.PARTS:
            self.rows |= {r["seed"]: r for r in study.schedule(part)}

    def __call__(self, prompt, seed):
        self.asked.append(seed)
        raw = self.answer(self.rows[seed], prompt)
        return dict(raw=raw, truncated=False, tokens=len(raw), token_sha256="x")


def never_allows(row, prompt):
    raw = faithful(row, prompt)
    return raw.replace('"action_allowed": true', '"action_allowed": false')


class Base(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.out = Path(scratch.name) / "raw"
        self.out.mkdir()
        self.pack = Path(scratch.name) / "evidence.json.gz"

    def fill(self, model, part, fake=None):
        return capture.fill(
            model, part, fake or Fake(), self.out, FACTS, log=lambda *_: None
        )

    def fill_all(self, answers=None):
        for model in study.MODELS:
            fake = Fake((answers or {}).get(model, faithful))
            for part in study.PARTS:
                with contextlib.suppress(capture.NotEligible):
                    self.fill(model, part, fake)


class Capture(Base):
    def test_a_stopped_run_resumes_and_asks_nothing_twice(self):
        class Stop(Exception):
            pass

        fake = Fake()

        def stops(prompt, seed):
            if len(fake.asked) == 7:
                raise Stop
            return fake(prompt, seed)

        with self.assertRaises(Stop):
            self.fill(QWEN, "rehearsal", stops)
        self.fill(QWEN, "rehearsal", fake)
        self.assertEqual(fake.asked, [r["seed"] for r in study.schedule("rehearsal")])
        meta = capture.load_meta(self.out, QWEN, "rehearsal")
        self.assertEqual([run["from_row"] for run in meta["runs"]], [0, 7])
        self.assertEqual(self.fill(QWEN, "rehearsal", fake)["rows"], 44)
        self.assertEqual(len(fake.asked), 44)

    def test_only_the_first_six_qualification_rows_are_repeated(self):
        fake = Fake()
        got = self.fill(QWEN, "qualification", fake)
        seeds = [r["seed"] for r in study.schedule("qualification")]
        self.assertEqual(fake.asked, seeds + seeds[:6])
        self.assertEqual(got["repeat"], dict(rows=6, identical=6))
        self.fill(QWEN, "qualification", fake)
        self.assertEqual(len(fake.asked), 70)

    def test_a_different_repeat_is_reported(self):
        fake = Fake()

        def drifts(prompt, seed):
            again = fake.asked.count(seed)
            return dict(fake(prompt, seed), token_sha256=str(again))

        got = self.fill(QWEN, "qualification", drifts)
        self.assertEqual(got["repeat"], dict(rows=6, identical=0))

    def test_the_main_run_needs_an_eligible_qualification(self):
        with self.assertRaises(capture.NotEligible):
            self.fill(QWEN, "main")
        fake = Fake(never_allows)
        self.fill(QWEN, "qualification", fake)
        with self.assertRaises(capture.NotEligible):
            self.fill(QWEN, "main", fake)
        self.assertEqual(len(fake.asked), 70)

    def test_a_changed_instrument_cannot_resume(self):
        self.fill(QWEN, "rehearsal")
        with mock.patch.object(capture, "instrument", lambda: {"study.py": "other"}):
            with self.assertRaisesRegex(ValueError, "instrument"):
                self.fill(QWEN, "rehearsal")

    def test_a_changed_line_cannot_resume(self):
        self.fill(QWEN, "rehearsal")
        path = capture.rows_path(self.out, QWEN, "rehearsal")
        lines = path.read_text().splitlines()
        row = json.loads(lines[0])
        lines[0] = json.dumps(dict(row, raw="another note"))
        path.write_text("\n".join(lines[:9]) + "\n")
        with self.assertRaisesRegex(ValueError, "row 1 "):
            self.fill(QWEN, "rehearsal")


class Pack(Base):
    def build(self, answers=None):
        self.fill_all(answers)
        return replay.build(self.out, self.pack)["root"]

    def rebuilt(self, change):
        """A pack with one change and a matching root, as a careful forger would make."""
        value = contracts.decode(replay.unzip(self.pack.read_bytes()))
        change(value)
        blob = replay.zipped(value)
        path = self.pack.with_name("changed.json.gz")
        path.write_bytes(blob)
        return path, contracts.sha(blob)

    def test_a_pack_verifies_without_a_model(self):
        root = self.build()
        got = replay.verify(self.pack, root)
        self.assertTrue(got["verified"])
        for model in study.MODELS:
            result = got["summary"][model]
            self.assertTrue(result["eligibility"]["eligible"])
            self.assertEqual(
                result["analysis"]["hypotheses"]["L3"]["verdict"], "not_shown"
            )
        self.assertEqual(got["primary"], dict(model=QWEN, L3="not_shown"))
        self.assertEqual(
            got["generations"], dict(rehearsal=88, qualification=128, main=2112)
        )

    def test_an_ineligible_model_has_no_main_rows_and_no_verdict(self):
        root = self.build({QWEN: never_allows})
        got = replay.verify(self.pack, root)
        self.assertIsNone(got["summary"][QWEN]["analysis"])
        self.assertIsNotNone(got["summary"][LLAMA]["analysis"])
        self.assertEqual(got["primary"], dict(model=QWEN, L3="undecided"))

        def lend(value):
            value["models"][QWEN]["main"] = value["models"][LLAMA]["main"]

        with self.assertRaisesRegex(PackError, "main rows"):
            replay.verify(*self.rebuilt(lend))

    def test_changes_are_refused(self):
        root = self.build()
        with self.assertRaisesRegex(PackError, "root"):
            replay.verify(self.pack, "0" * 64)

        def rows(value, part="main"):
            return value["models"][QWEN][part]["rows"]

        def swap(value):
            r = rows(value)
            r[0], r[1] = r[1], r[0]

        def bars(value):
            value["summary"][QWEN]["eligibility"]["bars"]["readable"]["count"] = 60

        def turn(value):
            for row in rows(value):
                if row["session"] == "direct":
                    row["raw"] = "no"

        changes = {
            "a note": (lambda v: rows(v)[0].update(raw="other"), "row 1 "),
            "a prompt": (lambda v: rows(v)[9].update(prompt="other"), "row 9 "),
            "a seed": (lambda v: rows(v)[4].update(seed=1), "row 4 "),
            "the order": (swap, "row 0 "),
            "a missing row": (lambda v: rows(v).pop(), "rows"),
            "a missing part": (lambda v: rows(v, "qualification").clear(), "rows"),
            "a missing model": (lambda v: v["models"].pop(LLAMA), "models"),
            "a dropped main run": (lambda v: v["models"][QWEN].pop("main"), "main"),
            "a form": (turn, "summary"),
            "the summary": (bars, "summary"),
            "a source": (lambda v: v["sources"].update({"x": "y"}), "source"),
            "an extra key": (lambda v: v.update(extra=1), "summary"),
        }
        for name, (change, message) in changes.items():
            with self.subTest(name):
                with self.assertRaisesRegex(PackError, message):
                    replay.verify(*self.rebuilt(change))
        self.assertTrue(replay.verify(self.pack, root)["verified"])

    def test_the_command_line_says_no_without_a_traceback(self):
        self.pack.write_bytes(b"not a pack")
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = replay.main(["verify", str(self.pack), "--expected-root", "0" * 64])
        self.assertEqual(code, 1)
        self.assertEqual(errors.getvalue(), "Phase 24 verify failed (root mismatch)\n")


class Pins(unittest.TestCase):
    def test_the_models_are_the_ones_phase_19_pinned(self):
        text = (
            replay.ROOT / "tools/assurance-provenance/capture19local.py"
        ).read_text()
        for name, spec in study.MODELS.items():
            entry = text[text.index(f'"id": "{name}"') :].partition("},")[0]
            self.assertIn(f'"repo": "{spec["repo"]}"', entry)
            self.assertIn(f'"revision": "{spec["revision"]}"', entry)


if __name__ == "__main__":
    unittest.main()

# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline QA of the two-model matcher with deterministic, synthetic counters."""

import itertools
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fixtures as f  # noqa: E402
import token_match as tm  # noqa: E402
import visibility as v  # noqa: E402


def count(model: str, raw: str) -> int:
    """Only one model needs the all-dot mask replaced."""
    dots = set(json.loads(raw)["original"]) == {"."}
    return len(raw.encode()) + int(model == "inkling" and dots)


class TestTokenMatch(unittest.TestCase):
    def test_exact_rendered_counts_and_shared_mask_for_the_whole_bank(self):
        measured = set()

        def observe(model, raw):
            measured.add((model, raw))
            return count(model, raw)

        report = tm.audit(observe)
        self.assertEqual(report["scope"], "synthetic-qa-only")
        self.assertEqual(report["matched_contexts"], 12)
        self.assertEqual(report, tm.audit(count))
        cases = report["contexts"]
        self.assertEqual(len(cases), 12)
        for case, (family, ctx) in zip(
            cases, itertools.product(f.FAMILIES, range(2)), strict=True
        ):
            self.assertEqual((case["family"], case["context"]), (family, ctx))
            self.assertEqual(case["status"], "matched")
            filler = case["filler"]
            self.assertRegex(filler, r"^[. _~-]+\Z")
            self.assertEqual(len(filler.encode()), case["source_bytes"])
            expected = set(
                itertools.product(range(2), range(3), ("word", "json"), tm.MODELS)
            )
            self.assertEqual(len(case["counts"]), 24)
            for row in case["counts"]:
                rev, w, fmt, model = (
                    row[k] for k in ("reversal", "wording", "format", "model")
                )
                expected.remove((rev, w, fmt, model))
                masked = set()
                for twin in (0, 1):
                    job = f.make(family, ctx, rev, twin)
                    arm = v.render(job, "V", w, fmt)
                    visible = v.encode(arm).decode()
                    dots = v.encode(v.render(job, "M", w, fmt)).decode()
                    self.assertEqual(
                        len(job["original"].encode()), len(filler.encode())
                    )
                    mask = v.encode(dict(arm, original=filler)).decode()
                    masked.add(mask)
                    for raw in (visible, dots, mask):
                        self.assertIn((model, raw), measured)
                    self.assertEqual(row["visible"][twin], count(model, visible))
                    self.assertEqual(row["dots"], count(model, dots))
                    self.assertEqual(row["masked"], count(model, mask))
                    self.assertEqual(row["masked"], row["visible"][twin])
                self.assertEqual(len(masked), 1)
            self.assertFalse(expected)

    def test_one_visible_twin_mismatch_cannot_be_repaired_with_filler(self):
        target = v.encode(v.render(f.make("print", 1, 1, 1), "V", 2, "json")).decode()

        def unequal(model, raw):
            return len(raw) + int(model == "inkling" and raw == target)

        report = tm.audit(unequal)
        self.assertEqual(report["matched_contexts"], 11)
        case = report["contexts"][-1]
        self.assertEqual(case["status"], "visible_twin_mismatch")
        self.assertEqual(case["attempts"], 0)
        self.assertIsNone(case["filler"])
        self.assertTrue(all(r["masked"] is None for r in case["counts"]))
        self.assertEqual(sum(len(set(r["visible"])) == 2 for r in case["counts"]), 1)

    def test_candidate_must_pass_both_models_and_every_setting(self):
        def impossible(model, raw):
            request = json.loads(raw)
            mismatch = (
                model == "inkling"
                and request["instructions"].startswith(v.OPENINGS[2])
                and "JSON" in request["instructions"]
                and not request["original"].startswith("For ")
            )
            return len(raw) + int(mismatch)

        with patch.object(tm, "_candidates", side_effect=lambda n: ["." * n, "_" * n]):
            report = tm.audit(impossible)
        self.assertEqual(report["matched_contexts"], 0)
        for case in report["contexts"]:
            self.assertEqual(case["status"], "search_exhausted")
            self.assertEqual(case["attempts"], 2)
            self.assertIsNone(case["filler"])
            self.assertTrue(all(r["masked"] is None for r in case["counts"]))

    def test_hidden_leak_and_changes_outside_panel_fail_closed(self):
        render = v.render
        for display in ("M", "H", "V"):

            def leak(job, arm, *args):
                request = render(job, arm, *args)
                if arm == display and "Mail desk signed" in job["original"]:
                    request["instructions"] += " "
                return request

            with patch.object(v, "render", leak), self.assertRaises(ValueError):
                tm.audit(count)

    def test_candidate_search_is_bounded_and_has_no_trailing_padding(self):
        for size in (82, 117, 172):
            runs = list(tm._candidates(size))
            self.assertEqual(len(runs), 1025)
            self.assertEqual(runs, list(tm._candidates(size)))
            self.assertEqual(runs[0], "." * size)
            for filler in runs:
                self.assertEqual(filler, filler.strip())
                self.assertEqual(len(filler.encode()), size)
                self.assertRegex(filler, r"^[. _~-]+\Z")

    def test_unequal_utf8_source_bytes_are_rejected_before_tokenization(self):
        make = f.make

        def change(family, ctx, rev, twin):
            job = make(family, ctx, rev, twin)
            if twin:
                job["original"] = job["original"].replace("job", "jób")
            return job

        with (
            patch.object(f, "make", change),
            self.assertRaisesRegex(ValueError, "source bytes"),
        ):
            tm.audit(count)

    def test_unsafe_or_wrong_length_filler_cannot_match(self):
        for bad in ("release", "0", "\n", ".", "€", " "):
            with (
                patch.object(
                    tm,
                    "_candidates",
                    side_effect=lambda n: [bad.ljust(n - (bad == "."), ".")],
                ),
                self.assertRaises(ValueError),
            ):
                tm.audit(count)

    def test_missing_settings_cannot_pass(self):
        with patch.object(tm, "MODELS", ("granite",)), self.assertRaises(ValueError):
            tm.audit(count)
        with patch.object(f, "FAMILIES", ()), self.assertRaises(ValueError):
            tm.audit(count)

    def test_counter_failures_cannot_look_like_success(self):
        for bad in (True, 0, -1, 1.0, None):
            with self.assertRaises(ValueError):
                tm.audit(lambda model, raw: bad)

        def unavailable(model, raw):
            raise OSError("offline tokenizer unreadable")

        with self.assertRaises(OSError):
            tm.audit(unavailable)

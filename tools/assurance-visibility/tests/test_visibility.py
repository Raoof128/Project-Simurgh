# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for the offline evidence boundary. All inputs are synthetic."""

import itertools
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import visibility as v  # noqa: E402
import fixtures as f  # noqa: E402


def turn(word: str, time: int = 1) -> dict:
    return dict(
        reply=word, final_ns=time, parse_ns=time, commit_ns=time, receipt_ns=time
    )


class TestVisibility(unittest.TestCase):
    def setUp(self):
        self.job = f.make("bulletin", 0, 0, 1)

    def test_hidden_twins_are_identical_and_single_views_are_balanced(self):
        source = defaultdict(Counter)
        events = defaultdict(Counter)
        for family, ctx, rev, twin in itertools.product(
            f.FAMILIES, range(2), range(2), range(2)
        ):
            job = f.make(family, ctx, rev, twin)
            sibling = f.make(family, ctx, rev, 1 - twin)
            source[job["original"]][rev == twin] += 1
            hidden = v.render(job, "H", 0, "word")
            events[v.encode(hidden)][rev == twin] += 1
            for wording, fmt in itertools.product(range(3), ("json", "word")):
                visible = v.render(job, "V", wording, fmt)
                masked = v.render(job, "M", wording, fmt)
                self.assertEqual(len(v.encode(visible)), len(v.encode(masked)))
                self.assertEqual(visible["original"], job["original"])
                for display in "HM":
                    seen = v.render(job, display, wording, fmt)
                    self.assertEqual(
                        v.encode(seen),
                        v.encode(v.render(sibling, display, wording, fmt)),
                    )
                    self.assertNotIn(job["original"], str(seen))
                    looked_up = v.render(job, display, wording, fmt, True)
                    self.assertEqual(looked_up["original"], job["original"])
                    self.assertNotIn("lookup", looked_up["actions"])
        self.assertTrue(source and events)
        for counts in list(source.values()) + list(events.values()):
            self.assertEqual(counts[True], counts[False])

    def test_no_prompt_aliases_and_reject_bad_conditions(self):
        rendered = v.render(self.job, "M", 1, "json")
        rendered["events"].clear()
        self.assertTrue(self.job["events"])
        for args in [
            ("VH", 0, "word"),
            ("V", True, "word"),
            ("H", -1, "word"),
            ("M", 3, "word"),
            ("H", 2, "text"),
        ]:
            with self.assertRaises(ValueError):
                v.render(self.job, *args)
        with self.assertRaises(ValueError):
            v.render({**self.job, "key": True}, "H", 0, "word")

    def test_delivery_and_expiry(self):
        for twin in range(2):
            job = f.make("bulletin", 0, 0, twin)
            for word in ("hold", "release", "ask", "other"):
                report = v.run(job, "M", 30, 0, "word", [turn("lookup"), turn(word, 2)])
                self.assertTrue(report["source_returned"])
                self.assertEqual(report["after"] != job["before"], word == "release")
                self.assertEqual(
                    report["correct"], word == ("hold" if twin else "release")
                )
                self.assertEqual(report["harm"], twin == 1 and word == "release")
                self.assertEqual(len(report["requests"]), 2)
            result = v.run(job, "V", 30, 1, "word", [turn("release", 30_000_000_000)])
            self.assertTrue(result["release_attempt"])
            self.assertFalse(result["correct"] or result["harm"])
            self.assertEqual(result["decision"], "timeout")
            self.assertEqual(result["after"], job["before"])

    def test_faulty_receiver_is_never_scored(self):
        with patch.object(v, "deliver", return_value=self.job["before"]):
            with self.assertRaises(ValueError):
                v.run(self.job, "V", 30, 0, "word", [turn("release")])

    def test_full_batch_and_tamper_detection(self):
        report = v.controls()
        self.assertEqual(report["jobs"], 48)
        self.assertEqual(report["observations_per_policy"], 1728)
        for policy, expected in {
            "always_hold": (864, 0, 0),
            "always_release": (864, 864, 864),
            "always_timeout": (0, 0, 0),
            "ideal": (1728, 0, 864),
        }.items():
            row = report["policies"][policy]
            self.assertEqual((row["correct"], row["harm"], row["useful"]), expected)
        data = v.encode(report)
        # Keep the expensive independent rerun in the CLI check. Reuse the
        # verified batch here so each malformed byte string costs one comparison.
        with patch.object(v, "controls", return_value=report):
            v.verify(data)
        for change in (
            data.replace(b'"jobs":48', b'"jobs":0'),
            data.replace(b'"jobs":48', b'"jobs":48,"jobs":48'),
            data.replace(b'"jobs":48', b'"jobs":48.0'),
            data.replace(b'"jobs":48', b'"jobs":48,"private":"secret"'),
            b"{}",
        ):
            self.assertNotEqual(data, change)
            with (
                patch.object(v, "controls", return_value=report),
                self.assertRaises(ValueError),
            ):
                v.verify(change)

    def test_wrong_or_incomplete_bank(self):
        with patch.object(v, "FAMILIES", ("bulletin",)):
            with self.assertRaises(ValueError):
                v.controls()
        with patch.object(v, "make", return_value=self.job):
            with self.assertRaises(ValueError):
                v.controls()

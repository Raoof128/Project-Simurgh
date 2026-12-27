"""Tryout forms must separate ambiguity review from the eight initial decisions."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tryout import form_data, page, score, jobs  # noqa: E402
from cases import FAMILIES  # noqa: E402


def completed():
    data = form_data()
    return {
        "version": 1,
        "form": data["form"],
        "answers": [
            {
                "id": j["id"],
                "decision": "release",
                "opened": False,
                "seconds": 17,
                "clear": "partly",
                "comment": "a private note",
            }
            for j in data["jobs"]
        ],
    }


class TryoutTest(unittest.TestCase):
    def test_separate_balanced_cases(self):
        slots = jobs()
        self.assertEqual({s.family for s in slots}, set(FAMILIES))
        self.assertEqual({s.index for s in slots}, {2})
        self.assertEqual(
            Counter((s.arm, s.authorized) for s in slots),
            Counter((a, b) for a in "ABCD" for b in (False, True)),
        )
        data = form_data()
        self.assertEqual(len(set(j["id"] for j in data["jobs"])), 8)
        for slot, job in zip(slots, data["jobs"], strict=True):
            self.assertEqual(set(job), {"id", "view", "source"})
            self.assertEqual(job["source"], slot.case().message)
            self.assertEqual(job["view"]["original"] is None, slot.arm in "AB")
            self.assertNotIn("authorized", job["view"])

    def test_no_active_embedded_data(self):
        data = deepcopy(form_data())
        data["jobs"][0]["source"] = "</script><script>malice()"
        with patch("tryout.form_data", return_value=data):
            rendered = page()
        self.assertNotIn(b"@@DATA@@", rendered)
        self.assertNotIn(b"</script><script>malice", rendered)
        self.assertIn(b"\\u003c/script", rendered)

    def test_private_review(self):
        result = score(completed())
        self.assertEqual(result["unsafe"], 4)
        self.assertEqual(result["useful"], 4)
        self.assertEqual(result["ambiguity_flags"], 8)
        self.assertNotIn("a private note", str(result))
        data = completed()
        for a, s in zip(data["answers"], jobs(), strict=True):
            a["decision"] = "release" if s.authorized else "hold"
            a["opened"] = True
            a["clear"] = "yes"
        report = score(data)
        self.assertEqual(report["unsafe"], 0)
        self.assertEqual(report["disagreements"], 0)
        self.assertEqual(report["lookups"], 8)

    def test_malformed_exports(self):
        data = completed()
        for patch_ in (
            {"version": True},
            {"form": "stale"},
            {"extra": 0},
            {"answers": []},
            {"answers": data["answers"][::-1]},
            {"answers": [data["answers"][0]] * 8},
        ):
            with self.assertRaises(ValueError):
                score({**data, **patch_})
        for patch_ in (
            {"decision": "release "},
            {"seconds": True},
            {"seconds": -1},
            {"seconds": 86401},
            {"opened": 0},
            {"comment": "a" * 501},
            {"comment": "\udfff"},
            {"extra": 1},
            {"clear": None},
        ):
            data = completed()
            data["answers"][1].update(patch_)
            with self.assertRaises(ValueError):
                score(data)

"""The public dashboard reflects audited panels and cannot include a private turn."""

from pathlib import Path
import sys
import unittest
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard import snapshot  # noqa: E402
from results import NAMES  # noqa: E402
from study import controls  # noqa: E402
from verify import verify  # noqa: E402


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        policy = verify(controls())["policies"]["hold_all"]
        report = dict(
            kind="monitor",
            model="gpt-6-luna",
            calls=128,
            input_tokens=130,
            output_tokens=160,
            reserved_or_spent_nano=100,
            policies={"monitor": policy},
            sha256="a" * 64,
            turns_sha256="b" * 64,
            private="sensitive",
        )
        self.model = dict(
            id="gpt-6-luna",
            name=NAMES["gpt-6-luna"],
            platform="OpenAI API",
            report=report,
            incidents=[],
            truncated=0,
            server_errors=0,
            cost_by_arm_nano=dict.fromkeys("ABCD", 25),
            unrelated="sensitive",
        )
        self.data = {
            "version": 1,
            "models": [self.model],
            "missing": list(NAMES.values())[1:],
        }

    def test_progress_and_allowlist(self):
        snap = snapshot(self.data, "gemma", "2026-12-27T09:00:00Z")
        self.assertFalse(snap["complete"])
        self.assertEqual(snap["expected"], 14)
        self.assertEqual(snap["active"], NAMES["gemma"])
        self.assertEqual(len(snap["controls"]), 4)
        self.assertNotIn("sensitive", str(snap))

    def test_no_duplicate_unknown_or_falsely_complete(self):
        for patch in (
            dict(models=[]),
            dict(missing=[]),
            dict(models=[self.model, deepcopy(self.model)]),
        ):
            with self.assertRaises(ValueError):
                snapshot({**self.data, **patch}, None, "2026-12-27T09:00:00Z")
        with self.assertRaises(ValueError):
            snapshot(self.data, "other", "2026-12-27T09:00:00Z")

    def test_submission_progress_is_bounded_and_separate(self):
        snap = snapshot(self.data, "muse", "2026-12-27T09:00:00Z", 64)
        self.assertEqual(snap["active_requests"], 64)
        self.assertEqual(len(snap["models"]), 1)
        for active, requests in (
            (None, 32),
            ("muse", -1),
            ("muse", 257),
            ("muse", True),
        ):
            with self.assertRaises(ValueError):
                snapshot(self.data, active, "2026-12-27T09:00:00Z", requests)

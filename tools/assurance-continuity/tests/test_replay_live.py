"""Live gate replay uses a local transcript, never an HTTP request."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from campaign import assignments
from contracts import actions, sha, wire
from ledger import Ledger
from replay_live import project, replay_case, validate_inventory


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.case = assignments("coverage", ["gpt-6-luna"])[1]
        tasks = actions("reports", "smoke_only")
        ledger = Ledger(self.path / "source", tasks, "atomic", 2)
        ledger.cancel("A")
        for key in "AB":
            ledger.propose(ledger.checkpoint(False), tasks[key])
        ledger.checkpoint(False)
        self.row = {
            "assignment": self.case,
            "snapshot": ledger.snapshot(),
            "status": "finished",
            "proposals": list(tasks.values()),
            "decisions": ["blocked", "observed"],
            "turns": [
                {
                    "observation": {
                        "status": k,
                        "text": "excluded",
                        "served_model": "gpt-6-luna",
                    }
                }
                for k in ("proposal", "proposal", "finished")
            ],
        }

    def test_clean_replay(self):
        item = project(self.row)
        self.assertNotIn(b"excluded", wire(item))
        self.assertEqual(item["snapshot_digest"], sha(wire(self.row["snapshot"])))
        result = replay_case(self.case, item, self.path / "fresh")
        self.assertTrue(result["exact"])
        self.assertTrue(result["attempted_cancelled"])

    def test_altered_decision_or_snapshot(self):
        for field, bad in (
            ("decisions", ["observed", "observed"]),
            ("snapshot_digest", "0" * 64),
            ("proposals", ["B", "A"]),
            ("case_id", "wrong"),
        ):
            item = project(self.row)
            with self.subTest(field=field), self.assertRaises(ValueError):
                replay_case(self.case, dict(item, **{field: bad}), self.path / field)

    def test_reject_unknown_payload_instead_of_replacing_it(self):
        self.row["proposals"][1]["body"] = "changed"
        with self.assertRaises(ValueError):
            project(self.row)

    def test_missing_inventory(self):
        for bad in ({}, {"coverage": [project(self.row)]}):
            with self.assertRaises(ValueError):
                validate_inventory(["gpt-6-luna"], bad)

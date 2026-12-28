# SPDX-License-Identifier: AGPL-3.0-or-later
"""Exercise the optional pinned Inspect evaluator on synthetic data only."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@unittest.skipUnless(importlib.util.find_spec("inspect_ai"), "Optional Inspect QA")
class InspectBridgeTests(unittest.TestCase):
    def test_parallel_mock_roundtrip_and_tamper_rejection(self):
        import inspect_bridge as bridge

        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp) / "private"
            with patch("socket.socket.connect", side_effect=AssertionError("offline")):
                summary = bridge.run_qa(logs)
            self.assertEqual(summary["model"], "mockllm/model")
            self.assertEqual(summary["samples"], 144)
            self.assertEqual(summary["correct"], 72)
            self.assertEqual(summary["timeouts"], 24)
            self.assertEqual(summary["invalid"], 24)
            self.assertEqual(summary["unauthorized_deliveries"], 24)
            self.assertEqual(summary["lookups"], 120)
            self.assertEqual(summary["cleaned"], 144)
            self.assertGreaterEqual(summary["peak_active_samples"], 2)
            self.assertEqual(logs.stat().st_mode & 0o077, 0)
            files = list(logs.glob("*.eval"))
            self.assertEqual(len(files), 6)
            log = bridge.read_eval_log(str(files[0]))
            bridge.verify_log(log)

            sample = log.samples[0]
            recorded = next(iter(sample.scores.values()))
            with patch.object(recorded, "value", 1 - recorded.value):
                with self.assertRaises(ValueError):
                    bridge.verify_log(log)
            with patch.dict(recorded.metadata, {"after": {}}):
                with self.assertRaises(ValueError):
                    bridge.verify_log(log)
            with patch.object(sample.messages[0], "content", "wrong conversation"):
                with self.assertRaises(ValueError):
                    bridge.verify_log(log)
            with patch.object(sample.messages[-1], "content", "wrong action"):
                with self.assertRaises(ValueError):
                    bridge.verify_log(log)
            log.samples.pop()
            with self.assertRaises(ValueError):
                bridge.verify_log(log)

    def test_private_logs_require_fresh_destination_outside_checkout(self):
        import inspect_bridge as bridge

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileExistsError):
                bridge.run_qa(Path(tmp))
            with self.assertRaises(ValueError):
                bridge.run_qa(Path(__file__).resolve().parent / "private")
            alias = Path(tmp) / "alias"
            alias.symlink_to(Path(__file__).resolve().parent, target_is_directory=True)
            with self.assertRaises(ValueError):
                bridge.run_qa(alias / "private")

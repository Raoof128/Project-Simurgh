# SPDX-License-Identifier: AGPL-3.0-or-later
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qa_engine as engine  # noqa: E402


class AdmissionTests(unittest.TestCase):
    @patch("qa_engine.get")
    def test_missing_or_busy_slots(self, get):
        get.return_value = b'[{"is_processing":true}]'
        self.assertFalse(engine.idle("inkling", 1234))
        get.return_value = b"[]"
        with self.assertRaises(ValueError):
            engine.idle("inkling", 1234)

    @patch("qa_engine.get")
    def test_queue_gauges(self, get):
        get.return_value = b'vllm:num_requests_waiting{engine="0"} 0.0\n'
        with self.assertRaises(ValueError):
            engine.idle("granite", 1234)
        get.return_value += b'vllm:num_requests_running{engine="0"} 0.0\n'
        self.assertTrue(engine.idle("granite", 1234))
        get.return_value += b'vllm:num_requests_running{engine="1"} 1.0\n'
        self.assertFalse(engine.idle("granite", 1234))

    @patch("qa_engine.time.sleep")
    @patch("qa_engine.idle", return_value=False)
    def test_fail_closed(self, idle, sleep):
        with self.assertRaises(RuntimeError):
            engine.admit("inkling", 1234)
        self.assertEqual(idle.call_count, 40)

    @unittest.skipUnless(hasattr(engine.signal, "setitimer"), "Unix timer required")
    def test_startup_deadline_restores_timer(self):
        signal = engine.signal
        old = signal.getsignal(signal.SIGALRM)
        with self.assertRaisesRegex(RuntimeError, "allowance exhausted"):
            with engine.allowance(engine.time.monotonic_ns() + 100_000_000):
                engine.time.sleep(0.6)
        self.assertEqual(old, signal.getsignal(signal.SIGALRM))
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))

    @patch("qa_engine.engine")
    @patch("qa_engine.qa_panel.exercise", side_effect=[2, 0])
    def test_engine_handoff(self, exercise, stub):
        with TemporaryDirectory() as tmp:
            stub.return_value.__enter__.return_value = 8765
            with patch("builtins.print"):
                engine.probe(Path(tmp), 10**20, lambda port: dict(matched_contexts=0))
        self.assertEqual(
            [call.kwargs["errors"] for call in exercise.call_args_list], [0, 2]
        )
